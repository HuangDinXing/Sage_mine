"""Builds the per-rule review agent graph.

Two shapes, selected by `user_config.reviewer_mode`:

- classic: a lead that delegates to text/style/image subagent relays.
- exp: no subagents; the lead reads thesis text, page layout and geometry,
  rendered pages, and image pixels with its own tools.

This module pulls in the deepagents/langchain agent stack, so import it
lazily (see `Reviewer.__create_agent`), not at module import time.
"""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from deepagents.backends import StateBackend
from deepagents.middleware.patch_tool_calls import PatchToolCallsMiddleware
from deepagents.middleware.subagents import CompiledSubAgent, SubAgentMiddleware
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, TodoListMiddleware
from langchain.agents.middleware.summarization import SummarizationMiddleware
from langchain.tools import BaseTool
from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.store.base import BaseStore
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.error_boundary import RunnableErrorBoundary
from agents.middleware.summarization import NotifyingSummarizationMiddleware
from agents.middleware.tool_dedup import DedupToolCallsMiddleware
from agents.providers.factory import ModelFactory
from agents.providers.model_retry import (
    create_model_retry_middleware,
    create_rate_limit_retry_middleware,
)
from agents.review.i18n import resolve_language_label
from agents.review.prompts import (
    IMAGE_AGENT_DESC,
    REVIEWER_PROMPT,
    REVIEWER_PROMPT_EXP,
    STYLE_AGENT_DESC,
    SUBAGENT_SYSTEM_PROMPT,
    TASK_SYSTEM_PROMPT,
    TASK_TOOL_DESCRIPTION,
    TEXT_AGENT_DESC,
    TODO_SYSTEM_PROMPT,
    TODO_TOOL_DESCRIPTION,
)
from agents.tools.image.assess_image_quality import assess_image_quality
from agents.tools.image.check_image import check_image
from agents.tools.image.read_image import read_image
from agents.tools.markdown import (
    grep,
    list_formulas,
    list_headings,
    list_images,
    list_tables,
    read_lines,
)
from agents.tools.pdf import (
    detect_cross_page_tables,
    get_document_summary,
    get_page_geometry,
    list_paragraph_styles,
    read_page_layout,
    screenshot_page,
    search_pdf_text,
)
from agents.tools.references import verify_references
from schemas import ReviewerMode
from schemas.review_task import ReviewIssueLLM

_LEAD_RECURSION_LIMIT = 200
_SUBAGENT_RECURSION_LIMIT = 80


class RuleAnalysisResponse(BaseModel):
    issues: list[ReviewIssueLLM] = Field(
        description="List of review issues found, or empty if none.",
    )


def build_reviewer_agent(context: AgentContext, store: BaseStore) -> Any:
    user_config = context.user_config
    provider_config = user_config.provider_config
    assert provider_config is not None, "Provider config must not be None"

    reviewer_model = ModelFactory.create_chat_model(
        config=provider_config,
        size="large",
    )
    sub_agent_model = ModelFactory.create_chat_model(
        config=provider_config,
        size="small",
    )

    is_exp = user_config.reviewer_mode == ReviewerMode.EXP
    language_label = resolve_language_label(user_config.language)

    reviewer_prompt = (REVIEWER_PROMPT_EXP if is_exp else REVIEWER_PROMPT).format(
        language_label=language_label,
        # Date only (no time) so the prompt stays stable within a day and
        # doesn't defeat provider prompt caching.
        current_date=datetime.now(ZoneInfo("Asia/Taipei")).strftime("%Y-%m-%d"),
    )

    reviewer_tools = _lead_tools(is_exp=is_exp)
    subagents = (
        []
        if is_exp
        else _build_subagents(
            sub_agent_model=sub_agent_model,
            language_label=language_label,
            store=store,
        )
    )

    return create_agent(
        reviewer_model,
        system_prompt=reviewer_prompt,
        tools=reviewer_tools,
        middleware=_lead_middleware(sub_agent_model, subagents, reviewer_tools),
        response_format=RuleAnalysisResponse,
        context_schema=AgentContext,
        store=store,
    ).with_config({"recursion_limit": _LEAD_RECURSION_LIMIT})


def _lead_tools(*, is_exp: bool) -> list[BaseTool]:
    tools = [
        list_headings,
        list_images,
        list_formulas,
        list_tables,
    ]
    if is_exp:
        tools += [
            read_lines,
            grep,
            read_image,
            assess_image_quality,
            read_page_layout,
            get_page_geometry,
            get_document_summary,
            screenshot_page,
            search_pdf_text,
            verify_references,
        ]
    return tools


def _build_subagents(
    sub_agent_model: BaseChatModel,
    language_label: str,
    store: BaseStore,
) -> list[CompiledSubAgent]:
    subagent_prompt = SUBAGENT_SYSTEM_PROMPT.format(language_label=language_label)
    summarization = SummarizationMiddleware(
        model=sub_agent_model,
        trigger=("tokens", 80000),
        keep=("messages", 6),
        trim_tokens_to_summarize=None,
    )

    def compile_subagent(
        name: str,
        description: str,
        tools: list[BaseTool],
    ) -> CompiledSubAgent:
        runnable = RunnableErrorBoundary(
            create_agent(  # type: ignore[misc]
                model=sub_agent_model,
                tools=tools,
                system_prompt=subagent_prompt,
                middleware=[
                    summarization,
                    create_rate_limit_retry_middleware(),
                    create_model_retry_middleware(),
                ],
                context_schema=AgentContext,
                store=store,
            ).with_config({"recursion_limit": _SUBAGENT_RECURSION_LIMIT}),
            name=name,
        )
        return CompiledSubAgent(
            name=name,
            description=description,
            runnable=runnable,
        )

    return [
        compile_subagent(
            name="text-agent",
            description=TEXT_AGENT_DESC,
            tools=[list_headings, read_lines, grep],
        ),
        compile_subagent(
            name="style-agent",
            description=STYLE_AGENT_DESC,
            tools=[list_paragraph_styles, detect_cross_page_tables],
        ),
        compile_subagent(
            name="image-agent",
            description=IMAGE_AGENT_DESC,
            tools=[check_image, assess_image_quality],
        ),
    ]


def _lead_middleware(
    sub_agent_model: BaseChatModel,
    subagents: list[CompiledSubAgent],
    reviewer_tools: list[BaseTool],
) -> list[AgentMiddleware[Any, Any]]:
    # Custom prompts: the upstream defaults force the final answer into the
    # turn AFTER the last write_todos, which burns two full-context model
    # calls on todo bookkeeping at the end of a run.
    middleware: list[AgentMiddleware[Any, Any]] = [
        TodoListMiddleware(
            system_prompt=TODO_SYSTEM_PROMPT,
            tool_description=TODO_TOOL_DESCRIPTION,
        )
    ]
    if subagents:
        middleware.append(
            SubAgentMiddleware(
                backend=StateBackend(),
                subagents=subagents,
                system_prompt=TASK_SYSTEM_PROMPT,
                task_description=TASK_TOOL_DESCRIPTION,
            ),
        )
    # Lead-only: dedup assumes a conversation that persists across the
    # run; subagents start fresh per dispatch and must not dedup.
    dedup = DedupToolCallsMiddleware(
        tool_names=[t.name for t in reviewer_tools],
    )
    middleware += [
        NotifyingSummarizationMiddleware(
            model=sub_agent_model,
            trigger=("tokens", 150000),
            keep=("messages", 6),
            trim_tokens_to_summarize=None,
            # Dedup's pointer messages assume the original result is still
            # in the conversation; a summary replaces those messages, so
            # the seen-set resets and re-fetches run for real again.
            on_summarize=dedup.clear,
        ),
        PatchToolCallsMiddleware(),
        dedup,
        # Innermost pair: only the failed model call is retried, not the
        # outer middleware. Rate-limit retry wraps the transient retry so a
        # 429 waits out the quota window while each attempt keeps its own
        # fresh 5xx budget.
        create_rate_limit_retry_middleware(),
        create_model_retry_middleware(),
    ]
    return middleware

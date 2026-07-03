import asyncio
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import structlog
from langchain_core.messages import HumanMessage
from langgraph.store.base import BaseStore
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.error_boundary import RunnableErrorBoundary
from agents.review.error_handling import create_error_response, create_timeout_response
from agents.review.prompts import (
    IMAGE_AGENT_DESC,
    RULE_AGENT_PROMPT,
    RULE_AGENT_PROMPT_EXP,
    STYLE_AGENT_DESC,
    SUBAGENT_SYSTEM_PROMPT,
    TASK_SYSTEM_PROMPT,
    TASK_TOOL_DESCRIPTION,
    TEXT_AGENT_DESC,
)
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
)
from schemas import Language, ReviewerMode, Rule
from schemas.review_task import ReviewIssue, ReviewIssueLLM
from utils import Config

logger = structlog.get_logger()

_LANGUAGE_LABEL_MAP = {
    Language.EN: "English (en)",
    Language.ZH_TW: "Traditional Chinese (繁體中文)",
}


def _resolve_language_label(language: Language) -> str:
    return _LANGUAGE_LABEL_MAP.get(language, _LANGUAGE_LABEL_MAP[Language.ZH_TW])


class RuleAnalysisResponse(BaseModel):
    issues: list[ReviewIssueLLM] = Field(
        description="List of review issues found, or empty if none.",
    )


class Reviewer:
    def __init__(
        self,
        config: Config,
        store: BaseStore,
    ) -> None:
        self._config = config
        self._store = store

    def __build_analysis_message(
        self,
        rule: Rule,
        language_label: str,
    ) -> HumanMessage:
        body = f"""\
Audit the thesis for violations of this rule.

**{rule.name}**
{rule.description}\
"""
        if rule.additional:
            body += f"\n\n<additional>\n{rule.additional}\n</additional>"
        body += f"\n\nReport language: {language_label}."
        return HumanMessage(body)

    def __create_agent(
        self,
        context: AgentContext,
    ) -> Any:
        user_config = context.user_config
        provider_config = user_config.provider_config
        assert provider_config is not None, "Provider config must not be None"

        from deepagents.backends import StateBackend  # noqa: PLC0415
        from deepagents.middleware.patch_tool_calls import (  # noqa: PLC0415
            PatchToolCallsMiddleware,
        )
        from deepagents.middleware.subagents import (  # noqa: PLC0415
            CompiledSubAgent,
            SubAgentMiddleware,
        )
        from langchain.agents import create_agent  # noqa: PLC0415
        from langchain.agents.middleware import (  # noqa: PLC0415
            AgentMiddleware,
            TodoListMiddleware,
        )
        from langchain.agents.middleware.summarization import (  # noqa: PLC0415
            SummarizationMiddleware,
        )

        from agents.common.model_retry import (  # noqa: PLC0415
            create_model_retry_middleware,
        )
        from agents.common.providers.factory import ModelFactory  # noqa: PLC0415
        from agents.common.tool_dedup import (  # noqa: PLC0415
            DedupToolCallsMiddleware,
        )
        from agents.tools.image.assess_image_quality import (  # noqa: PLC0415
            assess_image_quality,
        )
        from agents.tools.image.check_image import (  # noqa: PLC0415
            check_image,
        )
        from agents.tools.image.read_image import read_image  # noqa: PLC0415

        reviewer_model = ModelFactory.create_chat_model(
            config=provider_config,
            size="large",
        )
        sub_agent_model = ModelFactory.create_chat_model(
            config=provider_config,
            size="small",
        )

        # exp mode drops the text-agent relay: the lead reads thesis text
        # directly, so text findings skip one summarization hop.
        is_exp = user_config.reviewer_mode == ReviewerMode.EXP

        language_label = _resolve_language_label(user_config.language)
        subagent_prompt = SUBAGENT_SYSTEM_PROMPT.format(language_label=language_label)
        reviewer_prompt = (RULE_AGENT_PROMPT_EXP if is_exp else RULE_AGENT_PROMPT).format(
            language_label=language_label,
            current_date=datetime.now(ZoneInfo("Asia/Taipei")).strftime("%Y-%m-%d"),
        )

        reviewer_tools = [
            list_headings,
            list_images,
            list_formulas,
            list_tables,
        ]
        if is_exp:
            # exp also drops the style/image relays: the lead reads thesis
            # text, page geometry, rendered pages, and image pixels itself.
            reviewer_tools += [
                read_lines,
                grep,
                read_image,
                assess_image_quality,
                read_page_layout,
                get_page_geometry,
                get_document_summary,
                screenshot_page,
                detect_cross_page_tables,
            ]

        subagents = []
        if not is_exp:
            sub_agent_summarization = SummarizationMiddleware(
                model=sub_agent_model,
                trigger=("tokens", 80000),
                keep=("messages", 6),
                trim_tokens_to_summarize=None,
            )

            style_agent = RunnableErrorBoundary(
                create_agent(  # type: ignore[misc]
                    model=sub_agent_model,
                    tools=[
                        list_paragraph_styles,
                        detect_cross_page_tables,
                    ],
                    system_prompt=subagent_prompt,
                    middleware=[
                        sub_agent_summarization,
                        create_model_retry_middleware(),
                    ],
                    context_schema=AgentContext,
                    store=self._store,
                ).with_config({"recursion_limit": 80}),
                name="style-agent",
            )
            subagents.append(
                CompiledSubAgent(
                    name="style-agent",
                    description=STYLE_AGENT_DESC,
                    runnable=style_agent,
                ),
            )
            image_agent = RunnableErrorBoundary(
                create_agent(  # type: ignore[misc]
                    model=sub_agent_model,
                    tools=[
                        check_image,
                        assess_image_quality,
                    ],
                    system_prompt=subagent_prompt,
                    middleware=[
                        sub_agent_summarization,
                        create_model_retry_middleware(),
                    ],
                    context_schema=AgentContext,
                    store=self._store,
                ).with_config({"recursion_limit": 80}),
                name="image-agent",
            )
            subagents.append(
                CompiledSubAgent(
                    name="image-agent",
                    description=IMAGE_AGENT_DESC,
                    runnable=image_agent,
                ),
            )
            text_agent = RunnableErrorBoundary(
                create_agent(  # type: ignore[misc]
                    model=sub_agent_model,
                    tools=[
                        list_headings,
                        read_lines,
                        grep,
                    ],
                    system_prompt=subagent_prompt,
                    middleware=[
                        sub_agent_summarization,
                        create_model_retry_middleware(),
                    ],
                    context_schema=AgentContext,
                    store=self._store,
                ).with_config({"recursion_limit": 80}),
                name="text-agent",
            )
            subagents.insert(
                0,
                CompiledSubAgent(
                    name="text-agent",
                    description=TEXT_AGENT_DESC,
                    runnable=text_agent,
                ),
            )

        middleware: list[AgentMiddleware[Any, Any]] = [TodoListMiddleware()]
        if subagents:
            middleware.append(
                SubAgentMiddleware(
                    backend=StateBackend(),
                    subagents=subagents,
                    system_prompt=TASK_SYSTEM_PROMPT,
                    task_description=TASK_TOOL_DESCRIPTION,
                ),
            )
        middleware += [
            SummarizationMiddleware(
                model=sub_agent_model,
                trigger=("tokens", 150000),
                keep=("messages", 6),
                trim_tokens_to_summarize=None,
            ),
            PatchToolCallsMiddleware(),
            # Lead-only: its conversation persists across the whole rule
            # run, so an identical read-only call can safely point back to
            # the earlier result. Subagents start fresh per dispatch and
            # must not dedup.
            DedupToolCallsMiddleware(
                tool_names=[t.name for t in reviewer_tools],
            ),
            # Innermost model-call wrapper: retries transient provider
            # failures (5xx/429/transport) without losing agent progress.
            create_model_retry_middleware(),
        ]

        return create_agent(
            reviewer_model,
            system_prompt=reviewer_prompt,
            tools=reviewer_tools,
            middleware=middleware,
            response_format=RuleAnalysisResponse,
            context_schema=AgentContext,
            store=self._store,
        ).with_config({"recursion_limit": 200})

    async def ainvoke(
        self,
        rule: Rule,
        context: AgentContext,
    ) -> list[ReviewIssue]:
        if context.user_config.provider_config is None:
            msg = "Provider config is required for rule analysis"
            raise ValueError(msg)

        user_id = context.user_config.user_id
        thesis_id = context.thesis_id
        language = context.user_config.language
        language_label = _resolve_language_label(language)

        try:
            logger.info(
                "rule_analysis_started",
                rule=rule.name,
                user_id=str(user_id),
                thesis_id=str(thesis_id),
            )

            agent = self.__create_agent(context=context)

            result = await asyncio.wait_for(
                agent.ainvoke(
                    input={
                        "messages": [
                            self.__build_analysis_message(rule, language_label),
                        ],
                    },
                    context=context,
                    config={
                        "max_concurrency": 10,
                        "run_name": f"Rule: {rule.name}",
                        "tags": [f"rule:{rule.name}"],
                        "metadata": {
                            "rule_name": rule.name,
                            "rule_description": rule.description[:200],
                            "thesis_id": str(thesis_id),
                            "user_id": str(user_id),
                            "language": language.value,
                        },
                    },
                ),
                timeout=self._config.rule_analysis_timeout,
            )

            response: RuleAnalysisResponse = result["structured_response"]

            logger.info(
                "rule_analysis_completed",
                rule=rule.name,
                user_id=str(user_id),
                thesis_id=str(thesis_id),
                issues_found=len(response.issues),
            )

            issues = [
                ReviewIssue(rule_type=rule.name, **issue.model_dump())
                for issue in response.issues
            ]

        except TimeoutError:
            return create_timeout_response(
                rule,
                language,
                self._config.rule_analysis_timeout,
                user_id,
                thesis_id,
            )
        except Exception as e:
            return create_error_response(
                rule,
                e,
                language,
                user_id,
                thesis_id,
            )
        else:
            return issues

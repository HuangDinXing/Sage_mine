import asyncio
from typing import Any

import structlog
from langchain_core.messages import HumanMessage
from langgraph.store.base import BaseStore
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.error_boundary import RunnableErrorBoundary
from agents.review.error_handling import create_error_response, create_timeout_response
from agents.review.prompts import (
    IMAGE_CHECKER_DESC,
    IMAGE_CHECKER_SYSTEM_PROMPT,
    RULE_AGENT_PROMPT,
    STYLE_CHECKER_DESC,
    STYLE_CHECKER_SYSTEM_PROMPT,
    TASK_EXECUTOR_DESC,
    TASK_EXECUTOR_SYSTEM_PROMPT,
)
from agents.tools.retrieval import (
    grep_thesis_tool,
    read_lines,
    thesis_formula_search_tool,
    thesis_image_search_tool,
    thesis_punctuation_check_tool,
    thesis_table_search_tool,
    thesis_toc_tool,
)
from agents.tools.style_reader import (
    detect_cross_page_tables_tool,
    read_thesis_style_tool,
)
from schemas import Language, Rule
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


class RuleAgent:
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
            DEFAULT_GENERAL_PURPOSE_DESCRIPTION,
            DEFAULT_SUBAGENT_PROMPT,
            CompiledSubAgent,
            SubAgentMiddleware,
        )
        from langchain.agents import create_agent  # noqa: PLC0415
        from langchain.agents.middleware import TodoListMiddleware  # noqa: PLC0415
        from langchain.agents.middleware.summarization import (  # noqa: PLC0415
            SummarizationMiddleware,
        )

        from agents.common.providers.factory import ModelFactory  # noqa: PLC0415
        from agents.tools.image_reader.assess_image_quality_tool import (  # noqa: PLC0415
            assess_image_quality_tool,
        )
        from agents.tools.image_reader.check_image_tool import (  # noqa: PLC0415
            check_image_tool,
        )

        rule_agent_model = ModelFactory.create_chat_model(
            config=provider_config,
            size="large",
        )
        sub_agent_model = ModelFactory.create_chat_model(
            config=provider_config,
            size="small",
        )

        language_label = _resolve_language_label(user_config.language)
        task_executor_prompt = TASK_EXECUTOR_SYSTEM_PROMPT.format(
            language_label=language_label,
        )
        style_checker_prompt = STYLE_CHECKER_SYSTEM_PROMPT.format(
            language_label=language_label,
        )
        image_checker_prompt = IMAGE_CHECKER_SYSTEM_PROMPT.format(
            language_label=language_label,
        )
        rule_agent_prompt = RULE_AGENT_PROMPT.format(language_label=language_label)

        sub_agent_summarization = SummarizationMiddleware(
            model=sub_agent_model,
            trigger=("tokens", 80000),
            keep=("messages", 6),
            trim_tokens_to_summarize=None,
        )

        task_executor_runnable = RunnableErrorBoundary(
            create_agent(  # type: ignore[misc]
                model=sub_agent_model,
                tools=[
                    thesis_toc_tool,
                    read_lines,
                    grep_thesis_tool,
                ],
                system_prompt=task_executor_prompt,
                middleware=[sub_agent_summarization],
                context_schema=AgentContext,
                store=self._store,
            ).with_config({"recursion_limit": 80}),
            name="task-executor",
        )

        style_checker_runnable = RunnableErrorBoundary(
            create_agent(  # type: ignore[misc]
                model=sub_agent_model,
                tools=[
                    read_thesis_style_tool,
                    detect_cross_page_tables_tool,
                ],
                system_prompt=style_checker_prompt,
                middleware=[sub_agent_summarization],
                context_schema=AgentContext,
                store=self._store,
            ).with_config({"recursion_limit": 80}),
            name="style-checker",
        )

        image_checker_runnable = RunnableErrorBoundary(
            create_agent(  # type: ignore[misc]
                model=sub_agent_model,
                tools=[
                    check_image_tool,
                    assess_image_quality_tool,
                ],
                system_prompt=image_checker_prompt,
                middleware=[sub_agent_summarization],
                context_schema=AgentContext,
                store=self._store,
            ).with_config({"recursion_limit": 80}),
            name="image-checker",
        )

        general_purpose_runnable = create_agent(  # type: ignore[misc]
            model=sub_agent_model,
            tools=[thesis_toc_tool],
            system_prompt=DEFAULT_SUBAGENT_PROMPT,
            middleware=[sub_agent_summarization, PatchToolCallsMiddleware()],
            context_schema=AgentContext,
            store=self._store,
        ).with_config({"recursion_limit": 80})

        return (
            create_agent(  # type: ignore[misc]
                rule_agent_model,
                system_prompt=rule_agent_prompt,
                tools=[
                    thesis_toc_tool,
                    thesis_image_search_tool,
                    thesis_formula_search_tool,
                    thesis_punctuation_check_tool,
                    thesis_table_search_tool,
                    read_lines,
                    grep_thesis_tool,
                ],
                middleware=[
                    TodoListMiddleware(),
                    SubAgentMiddleware(
                        backend=StateBackend(),
                        subagents=[
                            CompiledSubAgent(
                                name="general-purpose",
                                description=DEFAULT_GENERAL_PURPOSE_DESCRIPTION,
                                runnable=general_purpose_runnable,
                            ),
                            CompiledSubAgent(
                                name="task-executor",
                                description=TASK_EXECUTOR_DESC,
                                runnable=task_executor_runnable,
                            ),
                            CompiledSubAgent(
                                name="style-checker",
                                description=STYLE_CHECKER_DESC,
                                runnable=style_checker_runnable,
                            ),
                            CompiledSubAgent(
                                name="image-checker",
                                description=IMAGE_CHECKER_DESC,
                                runnable=image_checker_runnable,
                            ),
                        ],
                    ),
                    SummarizationMiddleware(
                        model=sub_agent_model,
                        trigger=("tokens", 100000),
                        keep=("messages", 6),
                        trim_tokens_to_summarize=None,
                    ),
                    PatchToolCallsMiddleware(),
                ],
                response_format=RuleAnalysisResponse,
                context_schema=AgentContext,
                store=self._store,
            )
            .with_config({"recursion_limit": 100})
        )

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

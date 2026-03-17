import asyncio
from typing import Any
from uuid import UUID

from deepagents.middleware.patch_tool_calls import PatchToolCallsMiddleware
from deepagents.middleware.subagents import CompiledSubAgent, SubAgentMiddleware
from google.genai.errors import ClientError
from langchain.agents import create_agent
from langchain.agents.middleware import TodoListMiddleware
from langchain.agents.middleware.summarization import SummarizationMiddleware
from langchain_anthropic.middleware import AnthropicPromptCachingMiddleware
from langchain_core.messages import HumanMessage
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.mistakes_analysis.prompts import (
    IMAGE_CHECKER_DESC,
    IMAGE_CHECKER_SYSTEM_PROMPT,
    RULE_AGENT_PROMPT,
    STYLE_CHECKER_DESC,
    STYLE_CHECKER_SYSTEM_PROMPT,
    TASK_EXECUTOR_DESC,
    TASK_EXECUTOR_SYSTEM_PROMPT,
)
from agents.tools.retrieval import (
    read_lines,
    semantic_search,
    thesis_formula_search_tool,
    thesis_image_search_tool,
    thesis_toc_tool,
)
from agents.tools.style_reader import (
    detect_cross_page_tables_tool,
    read_thesis_style_tool,
)
from models import Language, Rule
from models.analysis_task import ThesisMistake
from models.user.user_config import UserConfigResponse
from utils import Config
from utils.logging_config import get_logger

logger = get_logger(__name__)

_LANGUAGE_LABEL_MAP = {
    Language.EN: "English (en)",
    Language.ZH_TW: "Traditional Chinese (繁體中文)",
}


class Mistake(BaseModel):
    location: str = Field(
        title="Mistake location",
        description="The full chapter/section where the mistake was found.",
    )
    explanation: str = Field(
        title="Explanation",
        description="Detailed explanation of why this violates the rule.",
    )
    suggestion: str = Field(
        title="Suggestion",
        description="Suggested fix for the author.",
    )


class Response(BaseModel):
    mistakes: list[Mistake] = Field(
        description="List of thesis mistakes found, or empty if none.",
    )


HTTP_RATE_LIMIT_EXCEEDED = 429


class RuleAgent:
    def __init__(
        self,
        config: Config,
    ) -> None:
        self._config = config

    def __build_analysis_message(self, rule: Rule) -> HumanMessage:
        return HumanMessage(f"""\
Analyze the thesis for violations of the following rule:

<rule>
<name>{rule.name}</name>
<description>{rule.description}</description>
</rule>

<additional>
{rule.additional if rule.additional else "None"}
</additional>
""")

    def __initialize_agent_client(
        self,
        user_config: UserConfigResponse,
    ) -> Any:
        provider_config = user_config.provider_config
        assert provider_config is not None, "Provider config must not be None"
        from agents.common.providers.factory import ModelFactory  # noqa: PLC0415
        from agents.tools.image_reader.assess_image_quality_tool import (  # noqa: PLC0415
            assess_image_quality_tool,
        )
        from agents.tools.image_reader.check_image_tool import (  # noqa: PLC0415
            check_image_tool,
        )

        model = ModelFactory.create_chat_model(config=provider_config)

        language_label = _LANGUAGE_LABEL_MAP.get(
            user_config.language,
            _LANGUAGE_LABEL_MAP[Language.ZH_TW],
        )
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

        task_executor_runnable = (
            create_agent(
                model=model,
                tools=[
                    semantic_search,
                    thesis_image_search_tool,
                    read_lines,
                    thesis_formula_search_tool,
                ],
                system_prompt=task_executor_prompt,
                context_schema=AgentContext,
            )
            .with_config({"recursion_limit": 30})
            .with_retry(stop_after_attempt=5, wait_exponential_jitter=True)
        )

        style_checker_runnable = (
            create_agent(
                model=model,
                tools=[
                    read_thesis_style_tool,
                    detect_cross_page_tables_tool,
                ],
                system_prompt=style_checker_prompt,
                context_schema=AgentContext,
            )
            .with_config({"recursion_limit": 30})
            .with_retry(stop_after_attempt=5, wait_exponential_jitter=True)
        )

        image_checker_runnable = (
            create_agent(
                model=model,
                tools=[
                    check_image_tool,
                    assess_image_quality_tool,
                ],
                system_prompt=image_checker_prompt,
                context_schema=AgentContext,
            )
            .with_config({"recursion_limit": 30})
            .with_retry(stop_after_attempt=5, wait_exponential_jitter=True)
        )

        return (
            create_agent(  # type: ignore[misc]
                model,
                system_prompt=rule_agent_prompt,
                tools=[thesis_toc_tool],
                middleware=[
                    TodoListMiddleware(),
                    SubAgentMiddleware(  # type: ignore[call-arg]
                        default_model=model,
                        default_tools=[thesis_toc_tool],
                        subagents=[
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
                        default_middleware=[
                            TodoListMiddleware(),
                            SummarizationMiddleware(
                                model=model,
                                trigger=("tokens", 170000),
                                keep=("messages", 6),
                                trim_tokens_to_summarize=None,
                            ),
                            AnthropicPromptCachingMiddleware(
                                unsupported_model_behavior="ignore",
                            ),
                            PatchToolCallsMiddleware(),
                        ],
                        default_interrupt_on=None,
                        general_purpose_agent=True,
                    ),
                    SummarizationMiddleware(
                        model=model,
                        trigger=("tokens", 170000),
                        keep=("messages", 6),
                        trim_tokens_to_summarize=None,
                    ),
                    AnthropicPromptCachingMiddleware(
                        unsupported_model_behavior="ignore",
                    ),
                    PatchToolCallsMiddleware(),
                ],
                response_format=Response,
                context_schema=AgentContext,
            )
            .with_config({"recursion_limit": 100})
            .with_retry(stop_after_attempt=5, wait_exponential_jitter=True)
        )

    def __error_response_from_exception(
        self,
        rule: Rule,
        e: Exception,
        user_id: UUID,
        thesis_id: UUID,
    ) -> list[ThesisMistake]:
        if isinstance(e, GraphRecursionError):
            logger.warning(
                "rule_analysis_recursion_limit_exceeded",
                rule=rule.name,
                user_id=str(user_id) if user_id else None,
                thesis_id=str(thesis_id) if thesis_id else None,
            )
            return [
                ThesisMistake(
                    rule_type=rule.name,
                    location="未知位置",
                    explanation="此規則檢查的範圍太大,超出了 Agent 執行次數的上限。",
                    suggestion="建議縮小規則檢查的範圍(例如:限定特定章節或段落)或將此規則拆分為多個較小的規則。",
                ),
            ]

        cause = getattr(e, "__cause__", None) or getattr(e, "__context__", None)

        is_client_error: bool = isinstance(
            e,
            ChatGoogleGenerativeAIError,
        ) and isinstance(
            cause,
            ClientError,
        )

        if not is_client_error:
            logger.exception(
                "rule_analysis_failed",
                rule=rule.name,
                user_id=str(user_id) if user_id else None,
                thesis_id=str(thesis_id) if thesis_id else None,
                error_type="unexpected",
            )
            return [
                ThesisMistake(
                    rule_type=rule.name,
                    location="未知位置",
                    explanation="規則分析失敗,無法提供詳細資訊。",
                    suggestion="請稍後重試或聯絡支援人員。",
                ),
            ]

        http_code = cause.code if cause else None
        message = cause.message if cause else "Unknown error"
        if http_code == HTTP_RATE_LIMIT_EXCEEDED:
            logger.warning(
                "rule_analysis_rate_limited",
                rule=rule.name,
                user_id=str(user_id) if user_id else None,
                thesis_id=str(thesis_id) if thesis_id else None,
                http_code=http_code,
            )
            return [
                ThesisMistake(
                    rule_type=rule.name,
                    location="未知位置",
                    explanation="規則分析因流量限制而無法完成。",
                    suggestion=message,
                ),
            ]

        logger.exception(
            "rule_analysis_client_error",
            rule=rule.name,
            user_id=str(user_id) if user_id else None,
            thesis_id=str(thesis_id) if thesis_id else None,
            http_code=http_code,
            error_message=message,
        )
        return [
            ThesisMistake(
                rule_type=rule.name,
                location="未知位置",
                explanation="未知的用戶端錯誤導致規則分析失敗。",
                suggestion=message,
            ),
        ]

    async def ainvoke(
        self,
        rule: Rule,
        context: AgentContext,
    ) -> list[ThesisMistake]:
        if context.user_config.provider_config is None:
            msg = "Provider config is required for rule analysis"
            raise ValueError(msg)

        try:
            logger.info(
                "rule_analysis_started",
                rule=rule.name,
                user_id=str(context.user_config.user_id),
                thesis_id=str(context.thesis.id),
            )

            agent = self.__initialize_agent_client(user_config=context.user_config)

            result = await asyncio.wait_for(
                agent.ainvoke(
                    input={
                        "messages": [self.__build_analysis_message(rule)],
                    },
                    context=context,
                ),
                timeout=self._config.rule_analysis_timeout,
            )

            response: Response = result["structured_response"]

            logger.info(
                "rule_analysis_completed",
                rule=rule.name,
                user_id=str(context.user_config.user_id),
                thesis_id=str(context.thesis.id),
                mistakes_found=len(response.mistakes),
            )

            return [
                ThesisMistake(
                    rule_type=rule.name,
                    location=mistake.location,
                    explanation=mistake.explanation,
                    suggestion=mistake.suggestion,
                )
                for mistake in response.mistakes
            ]
        except TimeoutError:
            logger.warning(
                "rule_analysis_timeout",
                rule=rule.name,
                user_id=str(context.user_config.user_id),
                thesis_id=str(context.thesis.id),
                timeout=self._config.rule_analysis_timeout,
            )
            return [
                ThesisMistake(
                    rule_type=rule.name,
                    location="未知位置",
                    explanation=f"此規則檢查超過時間上限 ({self._config.rule_analysis_timeout} 秒),已自動中止。",
                    suggestion="建議縮小規則檢查的範圍或簡化規則。",
                ),
            ]
        except Exception as e:
            return self.__error_response_from_exception(
                rule,
                e,
                user_id=context.user_config.user_id,
                thesis_id=context.thesis.id,
            )

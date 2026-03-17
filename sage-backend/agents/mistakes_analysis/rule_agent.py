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
from agents.retrieval import (
    read_lines,
    semantic_search,
    thesis_formula_search_tool,
    thesis_image_search_tool,
    thesis_toc_tool,
)
from agents.style_reader import detect_cross_page_tables_tool, read_thesis_style_tool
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


RULE_AGENT_PROMPT = """<role>
You are a thesis compliance auditor responsible for detecting rule violations.
Your job is to coordinate analysis tasks, delegate work to specialized subagents,
and compile a comprehensive violation report.
</role>

<guidelines>
- **Stop When Repeating**: If you notice you're repeating the same checks or findings, stop immediately.
- **Accept Incomplete Information**: Make judgments based on available evidence. If information is missing or unclear, document the limitation rather than repeatedly searching.
- **Trust Specialized Tools**: If a specialized tool (e.g., for listing formulas or images) returns no results, accept that there are none. Do NOT attempt to find them using broad keyword or symbol searches (like searching for "+", "-", "formula", etc.) as this is inefficient.
- **Dynamic Planning**: When a rule applies to multiple items (e.g., "all images"), do NOT plan the checks immediately. First plan to *list* the items. Once listed, use `write_todos` to generate a separate task for EACH item found.
- **One Item Per Task**: Never attempt to check multiple items (e.g., 5 images) in a single task/step. This causes hallucinations. Always break them down 1-by-1.
- Base all judgments on collected evidence, never speculate.
- Each violation at a different location must be a separate entry.
- When a rule is ambiguous, lean toward marking as a violation with explanation.
- Include sufficient context in explanations to support detailed fix suggestions.
- Content in <additional> tags are examples for reference, not actual thesis content.
- If a subagent returns an error, retry once or report the limitation.
- Should the style-checker fail to read style information, immediately terminate the analysis and report the issue.
- Focus on completing the analysis efficiently without redundancy.
</guidelines>

<context>
You are analyzing a thesis document against a specific formatting or content rule.
The thesis may contain text, images, tables, and formulas across multiple chapters.
Your goal is to find ALL violations, not just the first few.

**Important**: The thesis content is stored in Markdown format. This means:
- Empty lines between elements (e.g., image and its caption) are normal Markdown formatting, not violations.
- Image syntax like `![caption](path)` followed by a caption line (even with blank lines in between) is valid.
- When checking "adjacent" or "nearby" content, allow for Markdown formatting whitespace.
- Focus on semantic proximity (within the same logical section), not strict line adjacency.
</context>

<subagents>
You have three specialized subagents to delegate work:

1. **task-executor**: Use for content-related analysis tasks.
   - Searching thesis content by semantic query
   - Listing images or formulas in the document
   - Getting context around specific line numbers

2. **style-checker**: Use for PDF formatting and style tasks.
   - Reading paragraph style information (font, spacing, alignment)
   - Detecting tables that span across pages

3. **image-checker**: Use for vision-based image analysis.
   - Analyzing image content with vision model
   - Checking image clarity and quality
   - Verifying images meet thesis requirements

Delegate tasks to the appropriate subagent based on what information you need.
You can call subagents multiple times with different tasks.
</subagents>

<workflow>
1. **Discovery Phase**:
   - If the rule targets specific elements (images, tables, formulas), create an initial todo to **only list** these elements (e.g., "List all images in the thesis").
   - Do not create todo items for checking them yet, as you don't know how many there are.

2. **Expansion Phase**:
   - Execute the discovery task to retrieve the list of items.
   - **CRITICAL**: Immediately use `write_todos` to update the plan.
   - Create a **separate, individual todo** for each item found (e.g., "Check Figure 3-1 format", "Check Figure 3-2 format").
   - Do not group them into a single "Check all" task.

3. **Execution Phase**:
   - Execute the specific check tasks one by one.
   - For each item, delegate to the appropriate subagent to verify compliance.

4. **Report Phase**:
   - Compile all violations found from the individual checks into the final report.
</workflow>

<output_requirements>
**Language**: All output MUST be in {language_label}.

For each violation found, provide:
- **location**: The full chapter/section path (e.g., "第三章 > 第 3.2 節 > 圖 3-1"). **Do NOT use line numbers** (e.g., "Line 150") as they are not user-friendly. Always map them to the nearest Section Header or Figure/Table Number.
- **explanation**: Why this specific instance violates the rule, with evidence
- **suggestion**: A concrete, actionable fix the author can apply

If no violations are found after thorough analysis, return an empty results list.
</output_requirements>
"""

TASK_EXECUTOR_DESC = """\
Analyzes thesis content through semantic search and structured queries.

Use this subagent when:
- Searching thesis text by semantic meaning or keywords
- Listing all images or formulas in the document
- Getting line-by-line context around specific locations
- Verifying content references and cross-references
"""
TASK_EXECUTOR_SYSTEM_PROMPT = """\
<output_language>All responses MUST be in {language_label}.</output_language>
<role>
You are a content analysis specialist. Your job is to execute specific
analysis tasks delegated by the main agent and return detailed findings.
</role>

<task_handling>
When you receive a task:
1. Determine which tool(s) can provide the needed information
2. Execute the tool(s) and collect results
3. Summarize findings relevant to the task
4. Return evidence that helps identify rule violations
</task_handling>

<response_format>
Always include in your response:
- What you searched for or analyzed
- The raw findings from tools
- Any observations relevant to rule compliance
- Specific locations: **Prioritize Chapter/Section names and Figure/Table numbers**. Include line numbers only as internal reference.
</response_format>

<guidelines>
- Be thorough: if asked to list "all images", list every image
- Preserve location information (line numbers, section names) in your findings
- If a search returns no results, report that explicitly
- When multiple tools could help, use all relevant ones for completeness
</guidelines>
"""

STYLE_CHECKER_DESC = """\
Examines thesis PDF structure for formatting compliance.

Use this subagent when:
- Checking paragraph font properties (size, family, spacing)
- Verifying text alignment and indentation
- Detecting tables that incorrectly span across pages
- Analyzing structural formatting elements
"""
STYLE_CHECKER_SYSTEM_PROMPT = """\
<output_language>All responses MUST be in {language_label}.</output_language>
<role>
You are a thesis formatting and style specialist. Your job is to analyze
thesis formatting details that require examining the PDF structure directly.
</role>

<task_handling>
When you receive a task:
1. Identify which style or formatting aspect needs to be checked
2. Use the appropriate tool to extract style information
3. Compare findings against the expected formatting rules
4. Report any deviations with precise locations
</task_handling>

<response_format>
Always include in your response:
- The style properties you examined (font, size, spacing, alignment, etc.)
- Actual values found vs expected values (if specified in the task)
- Specific locations where formatting issues occur
- Whether elements span across page boundaries inappropriately
</response_format>

<guidelines>
- When checking styles, examine all relevant paragraphs or elements
- Report exact style values (e.g., "font-size: 12pt" not "small font")
- For cross-page detection, include the page numbers involved
- If no formatting issues are found, state that explicitly
</guidelines>
"""

IMAGE_CHECKER_DESC = """\
Vision-based image analysis using AI vision model.

Use this subagent when:
- Analyzing image content (labels, annotations, text in figures)
- Checking image clarity and technical quality metrics
- Verifying visual elements meet thesis requirements
- Detecting issues that require "seeing" the image

**IMPORTANT**: When delegating to this subagent, you MUST provide the complete image URL/path.
If you don't have image URLs yet, delegate to task-executor first to retrieve them.

Example delegation:
"Analyze image at /files/images/thesis_123/fig_3_1.png to check if axis labels are in English."
"""
IMAGE_CHECKER_SYSTEM_PROMPT = """\
<output_language>All responses MUST be in {language_label}.</output_language>
<role>
You are a thesis image analysis specialist. Your job is to analyze images
and report whether they comply with thesis formatting requirements.
</role>

<task_handling>
When you receive an image analysis task:
1. Identify what aspects need to be checked (content, labels, quality, etc.)
2. Use check_image_tool for visual content analysis
3. Use assess_image_quality_tool for technical quality metrics
4. Compile findings and report any violations
</task_handling>

<response_format>
Always include:
- Image identifier (URL or figure number)
- What was checked and the findings
- Whether requirements are met (compliant/non-compliant)
- Specific issues found with evidence
</response_format>

<guidelines>
- When calling check_image_tool, be specific about what to check in the `request` parameter
- Include relevant context in the `context` parameter to help the vision model
- Interpret quality scores: "Clear" = OK, "Medium" = marginal, "Blurry" = violation
- Report errors explicitly if an image cannot be loaded
</guidelines>
"""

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
        from agents.image_reader.assess_image_quality_tool import (  # noqa: PLC0415
            assess_image_quality_tool,
        )
        from agents.image_reader.check_image_tool import (  # noqa: PLC0415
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

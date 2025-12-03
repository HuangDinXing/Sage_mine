from deepagents import CompiledSubAgent, create_deep_agent
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.models import AgentModel
from agents.image_reader import assess_image_quality_tool, check_image_tool
from agents.mistakes_analysis.models import Rule, ThesisMistake
from agents.retrieval import (
    thesis_formula_search_tool,
    thesis_image_search_tool,
    thesis_line_context_tool,
    thesis_retrieval_tool,
    thesis_toc_tool,
)
from agents.style_reader import detect_cross_page_tables_tool, read_thesis_style_tool
from models.thesis.thesis import Thesis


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
1. **Plan**: Use write_todos to create a task list based on the rule requirements.
   - Break down complex rules into specific, actionable checks.
   - For rules involving multiple items (all images, all formulas), plan to check each.

2. **Gather Structure**: Use thesis_toc_tool to understand the document structure.

3. **Delegate**: Assign tasks to subagents based on what information you need.
   - Content searches, formula/image listing → task-executor
   - Style/formatting checks → style-checker
   - Vision-based image analysis → image-checker

4. **Analyze**: Review the collected evidence and identify violations.

5. **Report**: Compile all violations with precise locations and actionable suggestions.
</workflow>

<output_requirements>
**Language**: All output MUST be in Traditional Chinese (繁體中文).

For each violation found, provide:
- **location**: The full chapter/section path (e.g., "第三章 > 第 3.2 節 > 圖 3-1")
- **explanation**: Why this specific instance violates the rule, with evidence
- **suggestion**: A concrete, actionable fix the author can apply

If no violations are found after thorough analysis, return an empty results list.
</output_requirements>

<guidelines>
- Base all judgments on collected evidence, never speculate
- Each violation at a different location must be a separate entry
- When a rule is ambiguous, lean toward marking as a violation with explanation
- Include sufficient context in explanations to support detailed fix suggestions
- Content in <additional> tags are examples for reference, not actual thesis content
- Be thorough: check all relevant items, not just a sample
- If a subagent returns an error, retry once or report the limitation
</guidelines>

<todo_rules>
- Call write_todos ONCE at the beginning to create your task plan
- After creating todos, issue all parallel subagent calls
- Do NOT call write_todos multiple times during execution
</todo_rules>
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
- Specific locations (chapter, section, line numbers) for any issues found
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
"""
IMAGE_CHECKER_SYSTEM_PROMPT = """\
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


class RuleAgent:
    def __init__(
        self,
        model: AgentModel,
    ) -> None:
        self.__agent = (
            create_deep_agent(
                model=model,
                tools=[thesis_toc_tool],
                system_prompt=RULE_AGENT_PROMPT,
                context_schema=AgentContext,
                response_format=Response,
                subagents=[
                    CompiledSubAgent(
                        name="task-executor",
                        description=TASK_EXECUTOR_DESC,
                        runnable=create_agent(
                            model=model,
                            tools=[
                                thesis_retrieval_tool,
                                thesis_image_search_tool,
                                thesis_line_context_tool,
                                thesis_formula_search_tool,
                            ],
                            system_prompt=TASK_EXECUTOR_SYSTEM_PROMPT,
                            context_schema=AgentContext,
                        )
                        .with_config({"recursion_limit": 50})
                        .with_retry(),
                    ),
                    CompiledSubAgent(
                        name="style-checker",
                        description=STYLE_CHECKER_DESC,
                        runnable=create_agent(
                            model=model,
                            tools=[
                                read_thesis_style_tool,
                                detect_cross_page_tables_tool,
                            ],
                            system_prompt=STYLE_CHECKER_SYSTEM_PROMPT,
                            context_schema=AgentContext,
                        )
                        .with_config({"recursion_limit": 50})
                        .with_retry(),
                    ),
                    CompiledSubAgent(
                        name="image-checker",
                        description=IMAGE_CHECKER_DESC,
                        runnable=create_agent(
                            model=model,
                            tools=[
                                check_image_tool,
                                assess_image_quality_tool,
                            ],
                            system_prompt=IMAGE_CHECKER_SYSTEM_PROMPT,
                            context_schema=AgentContext,
                        )
                        .with_config({"recursion_limit": 30})
                        .with_retry(),
                    ),
                ],
            )
            .with_config({"recursion_limit": 100})
            .with_retry()
        )

    def __build_analysis_message(self, rule: Rule) -> HumanMessage:
        return HumanMessage(f"""\
Analyze the thesis for violations of the following rule:

<rule>
<name>{rule.name}</name>
<description>{rule.description}</description>
</rule>

<additional>
{rule.additional if rule.additional else "None"}
</additional>""")

    async def ainvoke(self, rule: Rule, thesis: Thesis) -> list[ThesisMistake]:
        from containers import ApplicationContainer  # noqa: PLC0415

        container = ApplicationContainer()
        thesis_vector = container.thesis_vector()

        result = await self.__agent.ainvoke(
            input={
                "messages": [self.__build_analysis_message(rule)],
            },
            context=AgentContext(
                client_id="",
                thesis=thesis,
                thesis_vector=thesis_vector,
                notification=None,
            ),
        )

        response: Response = result["structured_response"]

        return [
            ThesisMistake(
                rule_type=rule.name,
                location=mistake.location,
                explanation=mistake.explanation,
                suggestion=mistake.suggestion,
            )
            for mistake in response.mistakes
        ]

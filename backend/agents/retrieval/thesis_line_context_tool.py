from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext

THESIS_LINE_CONTEXT_DESC = """\
Retrieve specific lines from the thesis with surrounding context.

Use this tool when:
- Viewing content at a line number returned by other tools (formula, image, TOC)
- Examining text around a specific location for error analysis
- Getting precise text snippets for diff operations

Parameters:
- `line_number` (required): 1-based target line
- `context_lines` (optional, default=0): Lines to include before AND after
  Example: line_number=10, context_lines=2 → returns lines 8-12

Returns {lines: list[str], start_line: int, end_line: int} where:
- `lines`: List of text lines in the range
- `start_line`: Actual starting line number (1-based)
- `end_line`: Actual ending line number (inclusive)

Automatically clamps to valid range if line_number or context exceeds document bounds."""


class ThesisLineContextArgs(BaseModel):
    line_number: int = Field(..., description="1-based line number to retrieve")
    context_lines: int = Field(
        default=0,
        description="Number of surrounding lines to include on each side",
    )


@tool(
    description=THESIS_LINE_CONTEXT_DESC,
    args_schema=ThesisLineContextArgs,
)
async def thesis_line_context_tool(
    line_number: int,
    runtime: ToolRuntime[AgentContext],
    context_lines: int = 0,
) -> dict:
    lines = runtime.context.thesis.content.splitlines()
    total_lines = len(lines)
    idx = max(0, line_number - 1)
    start = max(0, idx - context_lines)
    end = min(total_lines, idx + context_lines + 1)

    return {
        "lines": lines[start:end],
        "start_line": start + 1,
        "end_line": end,
    }

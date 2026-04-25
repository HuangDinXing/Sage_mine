from typing import Any

from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

READ_LINES_DESC = """\
Reads a range of lines from the thesis by line number.

`context_lines` expands the range symmetrically on both sides: `line_number=10, context_lines=2` returns lines 8–12.\
"""


class ReadLinesArgs(BaseModel):
    line_number: int = Field(..., description="1-based line number to retrieve")
    context_lines: int = Field(
        default=0,
        description="Number of surrounding lines to include on each side",
    )


@tool(
    description=READ_LINES_DESC,
    args_schema=ReadLinesArgs,
)
async def read_lines(
    line_number: int,
    runtime: ToolRuntime[AgentContext],
    context_lines: int = 0,
) -> dict[str, Any]:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""
    lines = content.splitlines()
    total_lines = len(lines)
    idx = max(0, line_number - 1)
    start = max(0, idx - context_lines)
    end = min(total_lines, idx + context_lines + 1)

    return {
        "lines": lines[start:end],
        "start_line": start + 1,
        "end_line": end,
    }

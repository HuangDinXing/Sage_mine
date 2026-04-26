from typing import Any

from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

MAX_LINES = 50
MAX_CHARS = 8000

READ_LINES_DESC = f"""\
Reads an inclusive line range [start_line, end_line] from the thesis.

For surrounding context around a single line, pass `start_line=N-k, end_line=N+k`.

Limits: range must be at most {MAX_LINES} lines and the returned content at most {MAX_CHARS} characters. If you exceed either, narrow the range or locate a more specific anchor with `grep_thesis_tool` / `thesis_toc_tool` first.\
"""


class ReadLinesArgs(BaseModel):
    start_line: int = Field(..., description="1-based inclusive start line")
    end_line: int = Field(..., description="1-based inclusive end line")


@tool(
    description=READ_LINES_DESC,
    args_schema=ReadLinesArgs,
)
async def read_lines(
    start_line: int,
    end_line: int,
    runtime: ToolRuntime[AgentContext],
) -> dict[str, Any]:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""
    lines = content.splitlines()
    total_lines = len(lines)

    if start_line > end_line:
        return {
            "error": (
                f"start_line ({start_line}) must be <= end_line ({end_line})."
            ),
        }

    clamped_start = max(1, start_line)
    clamped_end = min(total_lines, end_line)

    if clamped_start > clamped_end:
        return {
            "error": (
                f"Requested range [{start_line}, {end_line}] is outside "
                f"thesis bounds [1, {total_lines}]."
            ),
        }

    requested_lines = clamped_end - clamped_start + 1
    if requested_lines > MAX_LINES:
        return {
            "error": (
                f"Requested {requested_lines} lines exceeds limit of {MAX_LINES}. "
                f"Narrow the range, or use `grep_thesis_tool` / `thesis_toc_tool` "
                f"to locate the relevant segment first."
            ),
        }

    selected = lines[clamped_start - 1 : clamped_end]
    content_str = "\n".join(selected)

    if len(content_str) > MAX_CHARS:
        return {
            "error": (
                f"Selected range produced {len(content_str)} characters, "
                f"exceeding limit of {MAX_CHARS}. Narrow the range, or use "
                f"`grep_thesis_tool` to find a more specific anchor."
            ),
        }

    return {
        "lines": selected,
        "start_line": clamped_start,
        "end_line": clamped_end,
    }

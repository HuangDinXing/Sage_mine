from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

MAX_LINES = 50
MAX_CHARS = 8000

_ERR_START_AFTER_END = "Error: start_line ({start}) must be <= end_line ({end})."

_ERR_RANGE_OUT_OF_BOUNDS = (
    "Error: requested range [{start}, {end}] is outside "
    "thesis bounds [1, {total}]."
)

_ERR_TOO_MANY_LINES = (
    "Error: requested {requested} lines exceeds limit of {limit}. "
    "Narrow the range, or use `grep` / `list_headings` to locate the "
    "relevant segment first."
)

_ERR_TOO_MANY_CHARS = (
    "Error: selected range produced {chars} characters, exceeding limit "
    "of {limit}. Narrow the range, or use `grep` to find a more specific "
    "anchor."
)

READ_LINES_DESC = f"""\
Reads an inclusive line range [start_line, end_line] from the thesis.

For surrounding context around a single line, pass `start_line=N-k, end_line=N+k`.

Limits: range must be at most {MAX_LINES} lines and the returned content at most {MAX_CHARS} characters. If you exceed either, narrow the range or locate a more specific anchor with `grep` / `list_headings` first.\
"""


class ReadLinesArgs(BaseModel):
    start_line: int = Field(..., description="1-based inclusive start line")
    end_line: int = Field(..., description="1-based inclusive end line")


def _read_lines_impl(content: str, start_line: int, end_line: int) -> str:
    if start_line > end_line:
        return _ERR_START_AFTER_END.format(start=start_line, end=end_line)

    lines = content.splitlines()
    total_lines = len(lines)

    clamped_start = max(1, start_line)
    clamped_end = min(total_lines, end_line)

    if clamped_start > clamped_end:
        return _ERR_RANGE_OUT_OF_BOUNDS.format(
            start=start_line,
            end=end_line,
            total=total_lines,
        )

    requested_lines = clamped_end - clamped_start + 1
    if requested_lines > MAX_LINES:
        return _ERR_TOO_MANY_LINES.format(
            requested=requested_lines,
            limit=MAX_LINES,
        )

    selected = lines[clamped_start - 1 : clamped_end]
    formatted = "\n".join(
        f"{i}: {line}"
        for i, line in enumerate(selected, start=clamped_start)
    )

    if len(formatted) > MAX_CHARS:
        return _ERR_TOO_MANY_CHARS.format(chars=len(formatted), limit=MAX_CHARS)

    return formatted


@tool(
    description=READ_LINES_DESC,
    args_schema=ReadLinesArgs,
)
async def read_lines(
    start_line: int,
    end_line: int,
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return _read_lines_impl(thesis.content or "", start_line, end_line)

import re
from typing import Any

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from .helpers import build_line_starts, get_line_number

THESIS_FORMULA_SEARCH_DESC = """\
Returns every LaTeX block formula (`$$...$$`) in the thesis as the complete, final enumeration. Inline `$...$` math is not included.

If the response reports no formulas, the thesis contains no block formulas. Do not use `grep_thesis_tool` to re-verify the absence.\
"""


@tool(description=THESIS_FORMULA_SEARCH_DESC)
async def thesis_formula_search_tool(
    runtime: ToolRuntime[AgentContext],
) -> list[dict[str, Any]] | str:
    pattern = r"\$\$(.*?)\$\$"
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""
    matches = list(re.finditer(pattern, content, re.DOTALL))

    if not matches:
        return (
            "The thesis contains no block formulas (`$$...$$`). "
            "This is the complete enumeration; do not grep for `$$` to re-check."
        )

    # Pre-compute line boundaries for efficient line number lookup
    line_starts = build_line_starts(content)
    return [
        {
            "formula": match.group(1).strip(),
            "line_number": get_line_number(line_starts, match.start()),
        }
        for match in matches
    ]

import re
from typing import Any

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext

from .helpers import build_line_starts, get_line_number

THESIS_FORMULA_SEARCH_DESC = """\
Lists every LaTeX block formula (`$$...$$`) in the thesis with its line number.

Inline `$...$` math is not included.\
"""


@tool(description=THESIS_FORMULA_SEARCH_DESC)
async def thesis_formula_search_tool(
    runtime: ToolRuntime[AgentContext],
) -> list[dict[str, Any]]:
    pattern = r"\$\$(.*?)\$\$"
    content = runtime.context.thesis.content or ""
    matches = list(re.finditer(pattern, content, re.DOTALL))

    # Pre-compute line boundaries for efficient line number lookup
    line_starts = build_line_starts(content)
    return [
        {
            "formula": match.group(1).strip(),
            "line_number": get_line_number(line_starts, match.start()),
        }
        for match in matches
    ]

import re

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext

from .helpers import build_line_starts, get_line_number

THESIS_FORMULA_SEARCH_DESC = """\
Search for all LaTeX block math formulas ($$...$$) in the thesis.

Use this tool when:
- Checking formula formatting or numbering conventions
- Locating specific equations for content review
- Verifying formula count or distribution across the document

Returns a list of {formula: str, line_number: int} where:
- `formula`: The LaTeX content between $$ delimiters (trimmed)
- `line_number`: 1-based line position for locating in source

Limitations:
- Only detects $$...$$ block formulas; inline $...$ math is NOT included
- May miss formulas with nested $$ or unusual escaping

Use `thesis_line_context_tool` with the returned line_number to view surrounding context."""


@tool(description=THESIS_FORMULA_SEARCH_DESC)
async def thesis_formula_search_tool(
    runtime: ToolRuntime[AgentContext],
) -> list[dict]:
    pattern = r"\$\$(.*?)\$\$"
    matches = list(re.finditer(pattern, runtime.context.thesis.content, re.DOTALL))

    # Pre-compute line boundaries for efficient line number lookup
    line_starts = build_line_starts(runtime.context.thesis.content)
    return [
        {
            "formula": match.group(1).strip(),
            "line_number": get_line_number(line_starts, match.start()),
        }
        for match in matches
    ]

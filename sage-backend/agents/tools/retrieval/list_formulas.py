import re

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from .helpers import build_line_starts, get_line_number

THESIS_FORMULA_SEARCH_DESC = """\
Returns every formula in the thesis as the complete, final enumeration.

If the response reports no formulas, the thesis contains no formulas. Do not use `grep` to re-verify the absence.\
"""


@tool(description=THESIS_FORMULA_SEARCH_DESC)
async def list_formulas(
    runtime: ToolRuntime[AgentContext],
) -> str:
    pattern = r"\$\$(.*?)\$\$"
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""
    matches = list(re.finditer(pattern, content, re.DOTALL))

    if not matches:
        return (
            "No formulas found in thesis. "
            "This is the complete enumeration; do not grep to re-verify."
        )

    line_starts = build_line_starts(content)
    out: list[str] = []
    for m in matches:
        start_line = get_line_number(line_starts, m.start())
        end_line = get_line_number(line_starts, max(m.end() - 1, m.start()))
        span = f"{start_line}" if start_line == end_line else f"{start_line}-{end_line}"
        formula = " ".join(m.group(0).split())
        out.append(f"{span}: {formula}")
    return "\n".join(out)

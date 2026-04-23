from typing import Any

from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext

_MAX_RESULTS = 100

GREP_THESIS_DESC = """\
Locate lines in the thesis that contain a literal keyword, returning their line numbers and matching line text.

Use this tool as a **locator**: feed it a short, distinctive keyword to find where something occurs, then read surrounding content with `read_lines` if needed.

Use this tool when:
- Verifying consistent use of formatting conventions (bracket types, citation markers, bullet symbols)
- Locating every occurrence of a literal token across the thesis
- Checking capitalization or spelling consistency of acronyms and proper nouns

Query strategy:
- Pass a **short, distinctive keyword** (e.g., `et al.`, `CNN`, `（`, `[1]`), not a full sentence or quoted passage.
- Long patterns containing spaces and punctuation are fragile and often miss despite the content being present. Prefer a one-or-two-token anchor.
- Multiple hits are expected and useful; pick the relevant ones by their line numbers and use `read_lines` for context.

Parameters:
- `pattern` (required): the literal keyword to find (matched as-is, not as a regex)
- `case_sensitive` (optional, default=True): set to False to catch variants like `YOLO` / `Yolo` / `yolo` in a single call

Returns {matches: list[{line_number, line}], total_matches: int, truncated: bool} where:
- `matches`: list of matches in document order, each with the 1-based line number and matching line text
- `total_matches`: total number of matching lines in the thesis (may exceed the returned list)
- `truncated`: True when `total_matches` exceeded the internal result cap"""


class GrepThesisArgs(BaseModel):
    pattern: str = Field(..., description="Literal keyword to find (not a regex)")
    case_sensitive: bool = Field(
        default=True,
        description="Set False to match variants of the same token regardless of case",
    )


@tool(
    description=GREP_THESIS_DESC,
    args_schema=GrepThesisArgs,
)
async def grep_thesis_tool(
    pattern: str,
    runtime: ToolRuntime[AgentContext],
    case_sensitive: bool = True,  # noqa: FBT001, FBT002
) -> dict[str, Any]:
    content = runtime.context.thesis.content or ""
    lines = content.splitlines()

    needle = pattern if case_sensitive else pattern.lower()
    matches: list[dict[str, Any]] = []
    total_matches = 0
    for idx, line in enumerate(lines):
        haystack = line if case_sensitive else line.lower()
        if needle not in haystack:
            continue
        total_matches += 1
        if len(matches) >= _MAX_RESULTS:
            continue
        matches.append(
            {
                "line_number": idx + 1,
                "line": line,
            },
        )

    return {
        "matches": matches,
        "total_matches": total_matches,
        "truncated": total_matches > len(matches),
    }

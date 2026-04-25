from typing import Any

from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

_MAX_RESULTS = 100

GREP_THESIS_DESC = """\
Locates lines in the thesis matching a literal keyword. Use it as a locator — not for reading whole sections (combine `thesis_toc_tool` with `read_lines` for that).

An empty result only means the pattern did not match; it is not evidence that the content is absent.

Query strategy: pass a short, distinctive anchor (`et al.`, `CNN`, `[1]`). Long patterns with spaces or punctuation are fragile and silently miss even when the content is present — prefer a one-or-two-token anchor.\
"""


class GrepThesisArgs(BaseModel):
    pattern: str = Field(..., description="Literal keyword to find (not a regex)")
    case_sensitive: bool = Field(
        default=True,
        description="Set False to match variants of the same token regardless of case",
    )
    identifiers_only: bool = Field(
        default=False,
        description="Return line numbers only; omit the matching line text. Use for pure enumeration.",
    )


@tool(
    description=GREP_THESIS_DESC,
    args_schema=GrepThesisArgs,
)
async def grep_thesis_tool(
    pattern: str,
    runtime: ToolRuntime[AgentContext],
    case_sensitive: bool = True,  # noqa: FBT001, FBT002
    identifiers_only: bool = False,  # noqa: FBT001, FBT002
) -> dict[str, Any] | str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""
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
        entry: dict[str, Any] = {"line_number": idx + 1}
        if not identifiers_only:
            entry["line"] = line
        matches.append(entry)

    if total_matches == 0:
        return (
            f"No lines matched pattern {pattern!r}. "
            "A grep miss does not prove the content is absent from the thesis."
        )

    return {
        "matches": matches,
        "total_matches": total_matches,
        "truncated": total_matches > len(matches),
    }

from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

_MAX_RESULTS = 100

_EMPTY_PATTERN_MSG = "Pattern is empty."

_NO_MATCH_TEMPLATE = (
    "No lines matched pattern {pattern!r}. "
    "A grep miss does not prove the content is absent from the thesis."
)

_TRUNCATED_TEMPLATE = "{body}\n({total} matches; showing first {shown})"

GREP_THESIS_DESC = """\
Locates lines in the thesis matching a literal keyword. Use it as a locator — not for reading whole sections (combine `list_headings` with `read_lines` for that).

An empty result only means the pattern did not match; it is not evidence that the content is absent.

Query strategy: pass a short, distinctive anchor (`et al.`, `CNN`, `[1]`). Long patterns with spaces or punctuation are fragile and silently miss even when the content is present — prefer a one-or-two-token anchor.\
"""


class GrepThesisArgs(BaseModel):
    pattern: str = Field(..., description="Literal keyword to find (not a regex)")
    case_sensitive: bool = Field(
        default=True,
        description="Set False to match variants of the same token regardless of case",
    )


def _grep_impl(content: str, pattern: str, *, case_sensitive: bool) -> str:
    if not pattern:
        return _EMPTY_PATTERN_MSG

    needle = pattern if case_sensitive else pattern.lower()
    all_matches = [
        (idx + 1, line)
        for idx, line in enumerate(content.splitlines())
        if needle in (line if case_sensitive else line.lower())
    ]

    if not all_matches:
        return _NO_MATCH_TEMPLATE.format(pattern=pattern)

    shown = all_matches[:_MAX_RESULTS]
    body = "\n".join(f"{line_no}: {line}" for line_no, line in shown)

    if len(all_matches) > len(shown):
        return _TRUNCATED_TEMPLATE.format(
            body=body,
            total=len(all_matches),
            shown=len(shown),
        )

    return body


@tool(
    description=GREP_THESIS_DESC,
    args_schema=GrepThesisArgs,
)
async def grep(
    pattern: str,
    runtime: ToolRuntime[AgentContext],
    case_sensitive: bool = True,  # noqa: FBT001, FBT002
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return _grep_impl(
        thesis.content or "",
        pattern,
        case_sensitive=case_sensitive,
    )

import re

from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

_MAX_RESULTS = 100
_MAX_CONTEXT_LINES = 5

_EMPTY_PATTERN_MSG = "Pattern is empty."

_INVALID_PATTERN_TEMPLATE = (
    "Invalid regex {pattern!r}: {error}. "
    "Escape characters that should match literally (e.g. \\[15\\]) or simplify "
    "the pattern."
)

_NO_MATCH_TEMPLATE = (
    "No lines matched pattern {pattern!r}. "
    "A grep miss does not prove the content is absent from the thesis. "
    "Do not probe literal variants one call at a time — cover the whole class "
    "with one pattern (character class, alternation, \\d) or switch strategy."
)

_TRUNCATED_TEMPLATE = "{body}\n({total} matches; showing first {shown})"

GREP_THESIS_DESC = """\
Locates lines in the thesis matching a regular expression (Python `re` syntax, applied per line). Use it as a locator — not for reading whole sections (combine `list_headings` with `read_lines` for that).

One well-chosen pattern beats many probes: to audit a whole class of tokens, cover it with a character class or alternation (`\\[\\d+\\]` for citation markers, `\\(20\\d{2}\\)` for author-year citations) instead of enumerating variants one call at a time.

Escape `[ ] ( ) .` with a backslash to match them literally (`\\[15\\]`). An empty result only means the pattern did not match; it is not evidence that the content is absent.\
"""


class GrepThesisArgs(BaseModel):
    pattern: str = Field(
        ...,
        description=(
            "Regular expression (Python re syntax); escape [ ] ( ) . with a "
            "backslash to match them literally"
        ),
    )
    case_sensitive: bool = Field(
        default=True,
        description="Set False to match variants of the same token regardless of case",
    )
    context_lines: int = Field(
        default=0,
        ge=0,
        le=_MAX_CONTEXT_LINES,
        description=(
            "Lines of context to include before and after each matching line; "
            "matching lines are marked with ':', context lines with '-'"
        ),
    )


def _format_context_blocks(
    lines: list[str],
    shown: list[int],
    context_lines: int,
) -> str:
    """Render matches with surrounding context, merging overlapping windows.

    Non-contiguous blocks are separated by `--` (grep convention). Matching
    lines use `N:` prefixes, context lines `N-`, so the caller can tell them
    apart.
    """
    visible: set[int] = set()
    for i in shown:
        visible.update(
            range(max(0, i - context_lines), min(len(lines), i + context_lines + 1)),
        )

    matched = set(shown)
    ordered = sorted(visible)
    blocks: list[list[int]] = [[ordered[0]]]
    for idx in ordered[1:]:
        if idx == blocks[-1][-1] + 1:
            blocks[-1].append(idx)
        else:
            blocks.append([idx])

    return "\n--\n".join(
        "\n".join(
            f"{i + 1}{':' if i in matched else '-'} {lines[i]}" for i in block
        )
        for block in blocks
    )


def _grep_impl(
    content: str,
    pattern: str,
    *,
    case_sensitive: bool,
    context_lines: int = 0,
) -> str:
    if not pattern:
        return _EMPTY_PATTERN_MSG

    try:
        compiled = re.compile(pattern, 0 if case_sensitive else re.IGNORECASE)
    except re.error as exc:
        return _INVALID_PATTERN_TEMPLATE.format(pattern=pattern, error=exc)

    lines = content.splitlines()
    match_indices = [i for i, line in enumerate(lines) if compiled.search(line)]

    if not match_indices:
        return _NO_MATCH_TEMPLATE.format(pattern=pattern)

    shown = match_indices[:_MAX_RESULTS]

    if context_lines > 0:
        body = _format_context_blocks(lines, shown, context_lines)
    else:
        body = "\n".join(f"{i + 1}: {lines[i]}" for i in shown)

    if len(match_indices) > len(shown):
        return _TRUNCATED_TEMPLATE.format(
            body=body,
            total=len(match_indices),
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
    context_lines: int = 0,
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return _grep_impl(
        thesis.content or "",
        pattern,
        case_sensitive=case_sensitive,
        context_lines=context_lines,
    )

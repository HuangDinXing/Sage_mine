import re

from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

_MAX_RESULTS = 100
_MAX_CONTEXT_LINES = 5
# Thesis markdown lines are whole paragraphs; clip each displayed line to a
# window around the match so a broad class scan stays complete AND compact.
# Dropping matches instead backfires: the agent re-probes with many narrow
# patterns to recover the hidden tail, which costs far more than showing it.
_MAX_LINE_CHARS = 150
# Final safety net for pathological cases only; with line clipping a full
# 100-match enumeration fits under this.
_MAX_OUTPUT_CHARS = 16000

_EMPTY_PATTERN_MSG = "Pattern is empty."

_INVALID_PATTERN_TEMPLATE = (
    "Invalid regex {pattern!r}: {error}. "
    "Escape characters that should match literally (e.g. \\[15\\]) or simplify "
    "the pattern."
)

_NO_MATCH_TEMPLATE = "No lines matched pattern {pattern!r}."

_TRUNCATED_TEMPLATE = "{body}\n({total} matches; showing first {shown})"

_CHAR_TRUNCATED_TEMPLATE = (
    "{body}\n({total} matches; output truncated at {limit} characters — "
    "narrow the pattern, lower context_lines, or read specific ranges with "
    "read_lines)"
)

GREP_THESIS_DESC = """\
Locates lines in the thesis matching a regular expression (Python `re` syntax, applied per line). Use it as a locator — not for reading whole sections (combine `list_headings` with `read_lines` for that).

One well-chosen pattern beats many probes: to audit a whole class of tokens, cover it with a character class or alternation (`\\[\\d+\\]` for citation markers, `\\(20\\d{2}\\)` for author-year citations) instead of enumerating variants one call at a time.

Escape `[ ] ( ) .` with a backslash to match them literally (`\\[15\\]`).

Long lines are clipped to a window around the match (marked with `…`); use `read_lines` to see a clipped line in full.\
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
            "matching lines are marked with ':', context lines with '-'. Keep "
            "0 for broad class scans; add context only once the scope is "
            "narrowed"
        ),
    )


def _clip_line(line: str, focus: int) -> str:
    """Clip a long line to a window around `focus` (a character offset)."""
    if len(line) <= _MAX_LINE_CHARS:
        return line

    lead = _MAX_LINE_CHARS // 3
    start = max(0, focus - lead)
    end = start + _MAX_LINE_CHARS
    if end > len(line):
        end = len(line)
        start = end - _MAX_LINE_CHARS

    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(line) else ""
    return f"{prefix}{line[start:end]}{suffix}"


def _format_context_blocks(
    lines: list[str],
    shown: list[int],
    context_lines: int,
    match_starts: dict[int, int],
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
            f"{i + 1}{':' if i in matched else '-'} "
            f"{_clip_line(lines[i], match_starts.get(i, 0))}"
            for i in block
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
    match_starts: dict[int, int] = {}
    for i, line in enumerate(lines):
        found = compiled.search(line)
        if found is not None:
            match_starts[i] = found.start()

    if not match_starts:
        return _NO_MATCH_TEMPLATE.format(pattern=pattern)

    match_indices = list(match_starts)
    shown = match_indices[:_MAX_RESULTS]

    if context_lines > 0:
        body = _format_context_blocks(lines, shown, context_lines, match_starts)
    else:
        body = "\n".join(
            f"{i + 1}: {_clip_line(lines[i], match_starts[i])}" for i in shown
        )

    if len(body) > _MAX_OUTPUT_CHARS:
        cut = body.rfind("\n", 0, _MAX_OUTPUT_CHARS)
        body = body[: cut if cut > 0 else _MAX_OUTPUT_CHARS]
        return _CHAR_TRUNCATED_TEMPLATE.format(
            body=body,
            total=len(match_indices),
            limit=_MAX_OUTPUT_CHARS,
        )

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

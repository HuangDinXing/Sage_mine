import re

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

THESIS_PUNCTUATION_CHECK_DESC = """\
Deterministic checker for the 標點符號格式 rule. One call returns the complete \
list of violations across the whole thesis. Do not re-verify with `grep`.\
"""


_CJK_RANGE = r"一-鿿㐀-䶿"

_MAX_EXAMPLES = 3
_LINE_QUOTE_MAX_LEN = 100

_EMPTY_THESIS_MSG = "Thesis is empty; no punctuation to check."
_NO_VIOLATIONS_MSG = "Punctuation is consistent; no violations found."

_BRACKET_SPACING_SKIP_PREV = "\n([{"


def _strip_noise(content: str) -> str:
    """Replace code blocks, inline code, math, and URLs with equal-length
    whitespace so character offsets (and therefore line numbers) survive."""

    def blank(match: re.Match[str]) -> str:
        return re.sub(r"[^\n]", " ", match.group(0))

    out = content
    for pattern in (
        r"```.*?```",  # fenced code blocks
        r"\$\$.*?\$\$",  # display math
        r"`[^`\n]+`",  # inline code
        r"\$[^$\n]+\$",  # inline math
        r"https?://\S+",  # URLs
    ):
        out = re.sub(pattern, blank, out, flags=re.DOTALL)

    return out


def _line_number(content: str, char_pos: int) -> int:
    return content.count("\n", 0, char_pos) + 1


def _line_quote(content: str, line_no: int) -> str:
    lines = content.splitlines()

    if line_no < 1 or line_no > len(lines):
        return ""

    text = lines[line_no - 1].strip()

    if len(text) > _LINE_QUOTE_MAX_LEN:
        text = text[:_LINE_QUOTE_MAX_LEN] + "…"

    return text


def _format_examples(
    matches: list[re.Match[str]],
    content: str,
) -> tuple[str, int]:
    """Return (formatted text, number of distinct lines shown)."""
    seen: set[int] = set()
    pieces: list[str] = []

    for m in matches:
        line_no = _line_number(content, m.start())

        if line_no in seen:
            continue

        seen.add(line_no)
        pieces.append(f"  {line_no}: {_line_quote(content, line_no)}")

        if len(pieces) >= _MAX_EXAMPLES:
            break

    return "\n".join(pieces), len(pieces)


def _check_brackets_unified(stripped: str, content: str) -> str | None:
    half = list(re.finditer(r"\(", stripped))
    full = list(re.finditer(r"（", stripped))

    if not half or not full:
        return None

    if len(half) >= len(full):
        minority, label = full, "full-width"
    else:
        minority, label = half, "half-width"

    examples, shown = _format_examples(minority, content)
    return (
        f'brackets-mixed: {len(half)} half-width "()", '
        f'{len(full)} full-width "（）"; '
        f"showing {shown} of {len(minority)} {label}\n"
        f"{examples}"
    )


def _check_bracket_spacing(stripped: str, content: str) -> str | None:
    with_space: list[re.Match[str]] = []
    no_space: list[re.Match[str]] = []

    for match in re.finditer(r"\(", stripped):
        idx = match.start()

        if idx == 0:
            continue

        prev = stripped[idx - 1]

        if prev in " \t":
            with_space.append(match)
        elif prev not in _BRACKET_SPACING_SKIP_PREV and not prev.isdigit():
            no_space.append(match)

    if not with_space or not no_space:
        return None

    if len(with_space) >= len(no_space):
        minority, label = no_space, "no-space"
    else:
        minority, label = with_space, "with-space"

    examples, shown = _format_examples(minority, content)
    return (
        f"bracket-spacing: {len(with_space)} with leading space, "
        f"{len(no_space)} without; "
        f"showing {shown} of {len(minority)} {label}\n"
        f"{examples}"
    )


def _check_sentence_punctuation(stripped: str, content: str) -> str | None:
    full_after_ascii = list(re.finditer(r"([a-zA-Z])([。,、])", stripped))
    half_after_cjk = list(
        re.finditer(rf"([{_CJK_RANGE}])([,.])(?=\s|$|[{_CJK_RANGE}])", stripped),
    )

    findings = sorted(full_after_ascii + half_after_cjk, key=lambda m: m.start())

    if not findings:
        return None

    examples, shown = _format_examples(findings, content)
    return (
        f"sentence-punct: {len(findings)} mixed-style sentence punctuations; "
        f"showing {shown}\n"
        f"{examples}"
    )


def _check_quotes_unified(stripped: str, content: str) -> str | None:
    cjk_q = list(re.finditer(r"[「」『』]", stripped))
    eng_q = list(re.finditer(r"[“”‘’]", stripped))

    if not cjk_q or not eng_q:
        return None

    if len(cjk_q) >= len(eng_q):
        minority, label = eng_q, "smart"
    else:
        minority, label = cjk_q, "CJK"

    examples, shown = _format_examples(minority, content)
    return (
        f'quotes-mixed: {len(cjk_q)} CJK「」, {len(eng_q)} smart " "; '
        f"showing {shown} of {len(minority)} {label}\n"
        f"{examples}"
    )


def _check_cjk_ascii_spacing(stripped: str, content: str) -> str | None:
    no_space = list(
        re.finditer(rf"[{_CJK_RANGE}][a-zA-Z0-9]|[a-zA-Z0-9][{_CJK_RANGE}]", stripped),
    )
    with_space = list(
        re.finditer(
            rf"[{_CJK_RANGE}] [a-zA-Z0-9]|[a-zA-Z0-9] [{_CJK_RANGE}]",
            stripped,
        ),
    )

    if not no_space or not with_space:
        return None

    if len(with_space) >= len(no_space):
        minority, label = no_space, "no-space"
    else:
        minority, label = with_space, "with-space"

    examples, shown = _format_examples(minority, content)
    return (
        f"cjk-ascii-spacing: {len(with_space)} with space, "
        f"{len(no_space)} without; "
        f"showing {shown} of {len(minority)} {label}\n"
        f"{examples}"
    )


def _check_punctuation_impl(content: str) -> str:
    if not content.strip():
        return _EMPTY_THESIS_MSG

    stripped = _strip_noise(content)

    findings: list[str] = []
    for check in (
        _check_brackets_unified,
        _check_bracket_spacing,
        _check_sentence_punctuation,
        _check_quotes_unified,
        _check_cjk_ascii_spacing,
    ):
        result = check(stripped, content)
        if result:
            findings.append(result)

    if not findings:
        return _NO_VIOLATIONS_MSG

    return "\n\n".join(findings)


@tool(description=THESIS_PUNCTUATION_CHECK_DESC)
async def check_punctuation(
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return _check_punctuation_impl(thesis.content or "")

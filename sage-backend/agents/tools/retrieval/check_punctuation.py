import re

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from .helpers import build_line_starts, get_line_number

THESIS_PUNCTUATION_CHECK_DESC = """\
Deterministic checker for the 標點符號格式 rule. One call returns the complete \
list of violations across the whole thesis. Do not re-verify with `grep`.\
"""


_CJK_RANGE = r"一-鿿㐀-䶿"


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


def _line_quote(
    content: str,
    line_starts: list[int],
    line_no: int,
    max_len: int = 100,
) -> str:
    if line_no < 1 or line_no > len(line_starts):
        return ""

    start = line_starts[line_no - 1]
    end = line_starts[line_no] if line_no < len(line_starts) else len(content)
    text = content[start:end].rstrip("\n").strip()

    if len(text) > max_len:
        text = text[:max_len] + "…"

    return text


def _format_examples(
    matches: list[re.Match[str]],
    content: str,
    line_starts: list[int],
    n: int = 3,
) -> tuple[str, int]:
    """Return (formatted text, number of distinct lines shown)."""
    seen: set[int] = set()
    pieces: list[str] = []
    for m in matches:
        line_no = get_line_number(line_starts, m.start())
        if line_no in seen:
            continue
        seen.add(line_no)
        quote = _line_quote(content, line_starts, line_no)
        pieces.append(f"  {line_no}: {quote}")
        if len(pieces) >= n:
            break
    return "\n".join(pieces), len(pieces)


def _check_brackets_unified(
    stripped: str,
    content: str,
    line_starts: list[int],
) -> str | None:
    half = list(re.finditer(r"\(", stripped))
    full = list(re.finditer(r"（", stripped))

    if not half or not full:
        return None

    if len(half) >= len(full):
        minority, label = full, "full-width"
    else:
        minority, label = half, "half-width"

    examples, shown = _format_examples(minority, content, line_starts)
    return (
        f'brackets-mixed: {len(half)} half-width "()", '
        f'{len(full)} full-width "（）"; '
        f"showing {shown} of {len(minority)} {label}\n"
        f"{examples}"
    )


def _check_bracket_spacing(
    stripped: str,
    content: str,
    line_starts: list[int],
) -> str | None:
    with_space: list[re.Match[str]] = []
    no_space: list[re.Match[str]] = []

    for match in re.finditer(r"\(", stripped):
        idx = match.start()
        if idx == 0:
            continue

        prev = stripped[idx - 1]
        if prev in " \t":
            with_space.append(match)
        elif prev not in "\n([" and not prev.isdigit() and prev != "{":
            no_space.append(match)

    if not with_space or not no_space:
        return None

    if len(with_space) >= len(no_space):
        minority, label = no_space, "no-space"
    else:
        minority, label = with_space, "with-space"

    examples, shown = _format_examples(minority, content, line_starts)
    return (
        f"bracket-spacing: {len(with_space)} with leading space, "
        f"{len(no_space)} without; "
        f"showing {shown} of {len(minority)} {label}\n"
        f"{examples}"
    )


def _check_sentence_punctuation(
    stripped: str,
    content: str,
    line_starts: list[int],
) -> str | None:
    full_after_ascii = list(re.finditer(r"([a-zA-Z])([。,、])", stripped))
    half_after_cjk = list(
        re.finditer(rf"([{_CJK_RANGE}])([,.])(?=\s|$|[{_CJK_RANGE}])", stripped),
    )

    findings = full_after_ascii + half_after_cjk

    if not findings:
        return None

    examples, shown = _format_examples(findings, content, line_starts)
    return (
        f"sentence-punct: {len(findings)} mixed-style sentence punctuations; "
        f"showing {shown}\n"
        f"{examples}"
    )


def _check_quotes_unified(
    stripped: str,
    content: str,
    line_starts: list[int],
) -> str | None:
    cjk_q = list(re.finditer(r"[「」『』]", stripped))
    eng_q = list(re.finditer(r"[“”‘’]", stripped))

    if not cjk_q or not eng_q:
        return None

    if len(cjk_q) <= len(eng_q):
        minority, label = cjk_q, "CJK"
    else:
        minority, label = eng_q, "smart"

    examples, shown = _format_examples(minority, content, line_starts)
    return (
        f'quotes-mixed: {len(cjk_q)} CJK「」, {len(eng_q)} smart " "; '
        f"showing {shown} of {len(minority)} {label}\n"
        f"{examples}"
    )


def _check_cjk_ascii_spacing(
    stripped: str,
    content: str,
    line_starts: list[int],
) -> str | None:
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

    examples, shown = _format_examples(minority, content, line_starts)
    return (
        f"cjk-ascii-spacing: {len(with_space)} with space, "
        f"{len(no_space)} without; "
        f"showing {shown} of {len(minority)} {label}\n"
        f"{examples}"
    )


@tool(description=THESIS_PUNCTUATION_CHECK_DESC)
async def check_punctuation(
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None

    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""

    if not content.strip():
        return "Thesis is empty; no punctuation to check."

    line_starts = build_line_starts(content)
    stripped = _strip_noise(content)

    findings: list[str] = []
    for check in (
        _check_brackets_unified,
        _check_bracket_spacing,
        _check_sentence_punctuation,
        _check_quotes_unified,
        _check_cjk_ascii_spacing,
    ):
        result = check(stripped, content, line_starts)
        if result:
            findings.append(result)

    if not findings:
        return "Punctuation is consistent; no violations found."

    return "\n\n".join(findings)

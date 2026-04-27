import re

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from .helpers import build_line_starts, get_line_number

THESIS_PUNCTUATION_CHECK_DESC = """\
Deterministic checker for the 標點符號格式 rule. One call returns the complete \
list of violations across the whole thesis. Do not re-verify with grep_thesis_tool.\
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


def _examples(
    matches: list[re.Match[str]],
    content: str,
    line_starts: list[int],
    n: int = 3,
) -> str:
    pieces = []
    
    for m in matches[:n]:
        line_no = get_line_number(line_starts, m.start())
        pieces.append(f"L{line_no}: {_line_quote(content, line_starts, line_no)}")
    
    return "; ".join(pieces)


def _check_brackets_unified(
    stripped: str,
    content: str,
    line_starts: list[int],
) -> str | None:
    half = list(re.finditer(r"\(", stripped))
    full = list(re.finditer(r"(", stripped))

    if not half or not full:
        return None

    if len(half) >= len(full):
        minority_matches, dominant, minority = full, "half-width ()", "full-width （）"
    else:
        minority_matches, dominant, minority = half, "full-width （）", "half-width ()"

    return (
        f"Mixed brackets: half-width () x{len(half)}, full-width （） x{len(full)}. "
        f"Minority ({minority}): {_examples(minority_matches, content, line_starts)}. "
        f"Standardize to {dominant} throughout."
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

    minority = no_space if len(with_space) >= len(no_space) else with_space

    return (
        f"Inconsistent space before half-width (: with-space x{len(with_space)}, "
        f"no-space x{len(no_space)}. Examples: {_examples(minority, content, line_starts)}. "
        "Apply one rule throughout."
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

    return (
        f"Mixed CJK/ASCII sentence punctuation: {len(findings)} cases. "
        f"Examples: {_examples(findings, content, line_starts)}. "
        "Use full-width 。,、 in Chinese sentences and half-width . , in English; do not mix."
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

    minority = cjk_q if len(eng_q) >= len(cjk_q) else eng_q

    return (
        f"Mixed quotes: CJK 「」/『』 x{len(cjk_q)}, smart “”/‘’ x{len(eng_q)}. "
        f"Minority examples: {_examples(minority, content, line_starts)}. "
        "Use one quote style throughout."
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

    minority = no_space if len(with_space) >= len(no_space) else with_space
    rule = "Insert spaces" if len(with_space) >= len(no_space) else "Remove spaces"

    return (
        f"Inconsistent CJK/ASCII spacing: with-space x{len(with_space)}, "
        f"no-space x{len(no_space)}. Examples: {_examples(minority, content, line_starts)}. "
        f"{rule} between CJK and ASCII throughout."
    )


@tool(description=THESIS_PUNCTUATION_CHECK_DESC)
async def thesis_punctuation_check_tool(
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

    return "\n".join(f"- {f}" for f in findings)

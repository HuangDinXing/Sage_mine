from collections.abc import Iterator
from dataclasses import dataclass
from re import Match
from typing import Any

import mistune
from langchain.tools import ToolRuntime, tool
from mistune.plugins.math import math as _default_math

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._line_tracking import line_tracking

THESIS_FORMULA_SEARCH_DESC = """\
Returns every formula in the thesis with its line range. The list is complete. Formulas are shown whitespace-collapsed on one line; long ones are clipped in the middle (marked ` … `). Use `read_lines` for the exact source.\
"""

_NO_FORMULAS_MSG = "The thesis contains no formulas; do not grep to re-verify."

_FORMULA_LINE_TEMPLATE = "{span}: {formula}"

# Formula rules judge the edges (numbering, terminal punctuation), so keep
# head and tail and drop the middle.
_MAX_FORMULA_CHARS = 120
_HEAD_CHARS = 90
_TAIL_CHARS = 25

_INLINE_BLOCK_MATH_PATTERN = r"\$\$(?P<inline_block_math_text>.+?)\$\$"


@dataclass
class Formula:
    line_number: int
    end_line: int
    text: str


def _parse_inline_block_math(
    _inline: mistune.InlineParser,
    m: Match[str],
    state: mistune.InlineState,
) -> int:
    state.append_token(
        {
            "type": "inline_block_math",
            "raw": m.group("inline_block_math_text"),
        },
    )
    return m.end()


def _thesis_math_plugin(md: mistune.Markdown) -> None:
    """Adds block_math, inline_math, and a single-line $$x$$ inline-block form."""
    _default_math(md)
    md.inline.register(
        "inline_block_math",
        _INLINE_BLOCK_MATH_PATTERN,
        _parse_inline_block_math,
        before="inline_math",
    )


def _normalize(raw: str) -> str:
    return " ".join(raw.split())


def _format_span(item: Formula) -> str:
    if item.line_number == item.end_line:
        return str(item.line_number)

    return f"{item.line_number}-{item.end_line}"


def _walk_inline_block_math(node: Any) -> Iterator[dict[str, Any]]:
    if not isinstance(node, dict):
        return

    if node.get("type") == "inline_block_math":
        yield node
        return

    for child in node.get("children") or []:
        yield from _walk_inline_block_math(child)


def _formulas_from_block_math(token: dict[str, Any]) -> Formula:
    start = token["_line"]
    raw: str = token.get("raw", "")
    end = start + raw.count("\n") + 2

    return Formula(
        line_number=start,
        end_line=end,
        text=_normalize(f"$$\n{raw}\n$$"),
    )


def _formulas_from_inline_block(
    token: dict[str, Any],
    block_source: str,
    start_line: int,
) -> list[Formula]:
    formulas: list[Formula] = []
    cursor = 0

    for math in _walk_inline_block_math(token):
        target = f"$${math['raw']}$$"
        pos = block_source.find(target, cursor)

        if pos == -1:
            continue

        line_no = start_line + block_source.count("\n", 0, pos)
        formulas.append(
            Formula(
                line_number=line_no,
                end_line=line_no,
                text=_normalize(target),
            ),
        )
        cursor = pos + len(target)

    return formulas


def _extract_formulas(content: str) -> list[Formula]:
    if not content:
        return []

    markdown = mistune.create_markdown(
        renderer=None,
        plugins=[_thesis_math_plugin, line_tracking],
    )
    tokens, _ = markdown.parse(content)

    if isinstance(tokens, str):
        return []

    lines = content.splitlines()
    total_lines = len(lines)
    tracked = [t for t in tokens if "_line" in t]
    formulas: list[Formula] = []

    for idx, token in enumerate(tracked):
        if token.get("type") == "block_math":
            formulas.append(_formulas_from_block_math(token))
            continue

        start = token["_line"]
        end = tracked[idx + 1]["_line"] - 1 if idx + 1 < len(tracked) else total_lines
        block_source = "\n".join(lines[start - 1 : end])
        formulas.extend(_formulas_from_inline_block(token, block_source, start))

    return formulas


def _clip_formula(text: str) -> str:
    if len(text) <= _MAX_FORMULA_CHARS:
        return text

    return f"{text[:_HEAD_CHARS]} … {text[-_TAIL_CHARS:]}"


def _list_formulas_impl(content: str) -> str:
    items = _extract_formulas(content)

    if not items:
        return _NO_FORMULAS_MSG

    return "\n".join(
        _FORMULA_LINE_TEMPLATE.format(
            span=_format_span(item),
            formula=_clip_formula(item.text),
        )
        for item in items
    )


@tool(description=THESIS_FORMULA_SEARCH_DESC)
async def list_formulas(
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return _list_formulas_impl(thesis.content or "")

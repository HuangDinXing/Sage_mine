from dataclasses import dataclass
from re import Match
from typing import Any

import mistune
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

THESIS_TOC_DESC = """\
Returns every heading and its line range in the thesis, as the complete, final enumeration.

If the response reports no headings, the thesis contains no sections. Do not use `grep` to re-verify the absence.\
"""

_NO_HEADINGS_MSG = (
    "No headings found in thesis. "
    "This is the complete enumeration; do not grep to re-verify."
)

_HEADING_LINE_TEMPLATE = "{span}: {marker} {text}"


@dataclass
class Heading:
    level: int
    text: str
    line_number: int
    end_line: int


class _LineTrackingBlockParser(mistune.block_parser.BlockParser):
    """BlockParser that records 1-based source line numbers on heading tokens."""

    def parse_atx_heading(
        self,
        m: Match[str],
        state: mistune.BlockState,
    ) -> int:
        line_no = state.src.count("\n", 0, m.start()) + 1
        result = super().parse_atx_heading(m, state)

        state.tokens[-1]["_line"] = line_no
        state.tokens[-1]["_title_lines"] = 1

        return result

    def parse_setex_heading(
        self,
        m: Match[str],
        state: mistune.BlockState,
    ) -> int | None:
        last_token = state.last_token()
        heading_line: int | None = None
        title_lines = 0

        if last_token and last_token["type"] == "paragraph":
            underline_line = state.src.count("\n", 0, m.start()) + 1
            title_lines = last_token["text"].count("\n")
            heading_line = underline_line - title_lines

        result = super().parse_setex_heading(m, state)

        if (
            heading_line is not None
            and state.tokens
            and state.tokens[-1].get("type") == "heading"
        ):
            state.tokens[-1]["_line"] = heading_line
            state.tokens[-1]["_title_lines"] = title_lines

        return result


def _heading_text(token: dict[str, Any], lines: list[str]) -> str:
    """Read raw heading text from source lines without further processing."""
    line_no: int = token["_line"]
    raw_first_line: str = lines[line_no - 1]

    if token.get("style") != "atx":
        return raw_first_line

    level: int = token["attrs"]["level"]

    return raw_first_line.lstrip(" \t")[level:].lstrip(" \t")


def _attach_end_lines(items: list[Heading], total_lines: int) -> list[Heading]:
    """Fill each item's end_line based on the next same-or-higher-level heading."""
    for idx, item in enumerate(items):
        end_line = total_lines

        for nxt in items[idx + 1 :]:
            if nxt.level <= item.level:
                end_line = nxt.line_number - 1
                break

        item.end_line = max(item.line_number, end_line)

    return items


def _extract_headings(content: str) -> list[Heading]:
    if not content:
        return []

    markdown = mistune.Markdown(renderer=None, block=_LineTrackingBlockParser())
    tokens, _ = markdown.parse(content)

    if isinstance(tokens, str):
        return []

    lines = content.splitlines()
    items: list[Heading] = []

    for token in tokens:
        if token.get("type") != "heading" or "_line" not in token:
            continue

        line_no = token["_line"]
        items.append(
            Heading(
                level=token["attrs"]["level"],
                text=_heading_text(token, lines),
                line_number=line_no,
                end_line=line_no,
            ),
        )

    return _attach_end_lines(items, len(lines))


def _format_span(item: Heading) -> str:
    if item.line_number == item.end_line:
        return str(item.line_number)

    return f"{item.line_number}-{item.end_line}"


def _list_headings_impl(content: str) -> str:
    items = _extract_headings(content)

    if not items:
        return _NO_HEADINGS_MSG

    return "\n".join(
        _HEADING_LINE_TEMPLATE.format(
            span=_format_span(item),
            marker="#" * item.level,
            text=item.text,
        )
        for item in items
    )


@tool(description=THESIS_TOC_DESC)
async def list_headings(
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return _list_headings_impl(thesis.content or "")

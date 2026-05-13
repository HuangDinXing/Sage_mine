from dataclasses import dataclass

import mistune
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._line_tracking import line_tracking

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


def _heading_text(line: str, level: int) -> str:
    return line.lstrip(" \t")[level:].lstrip(" \t")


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

    markdown = mistune.create_markdown(renderer=None, plugins=[line_tracking])
    tokens, _ = markdown.parse(content)

    if isinstance(tokens, str):
        return []

    lines = content.splitlines()
    items: list[Heading] = []

    for token in tokens:
        if token.get("type") != "heading" or "_line" not in token:
            continue

        if token.get("style") == "setext":
            continue

        line_no: int = token["_line"]
        level: int = token["attrs"]["level"]
        items.append(
            Heading(
                level=level,
                text=_heading_text(lines[line_no - 1], level),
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

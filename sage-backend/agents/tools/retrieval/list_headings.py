from collections.abc import Iterator
from typing import Any

import mistune
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis
from schemas.thesis.thesis import ThesisResponse

THESIS_TOC_DESC = """\
Returns every heading and its line range in the thesis, as the complete, final enumeration.

If the response reports no headings, the thesis contains no sections. Do not use `grep` to re-verify the absence.\
"""


class TocItem(BaseModel):
    level: int = Field(
        ...,
        ge=1,
        le=6,
        description="Heading level from 1 to 6",
    )
    text: str = Field(
        ...,
        min_length=1,
        description="The heading text content",
    )
    line_number: int = Field(
        ...,
        ge=1,
        description="1-based start line of the heading",
    )
    end_line: int = Field(
        ...,
        ge=1,
        description="1-based inclusive end line of the section's full subtree",
    )


def extract_toc(thesis: ThesisResponse) -> list[TocItem]:
    markdown = mistune.create_markdown(renderer=None)
    content = thesis.content or ""
    tokens, _ = markdown.parse(content)
    if isinstance(tokens, str):
        return []
    cursor = [0]
    raw_items = list(_iter_headings(tokens, content, cursor))
    total_lines = content.count("\n") + 1 if content else 0
    return _attach_end_lines(raw_items, total_lines)


def _attach_end_lines(items: list[TocItem], total_lines: int) -> list[TocItem]:
    """Fill each item's end_line based on the next same-or-higher-level heading."""
    for idx, item in enumerate(items):
        end_line = total_lines
        for nxt in items[idx + 1 :]:
            if nxt.level <= item.level:
                end_line = nxt.line_number - 1
                break
        item.end_line = max(item.line_number, end_line)
    return items


def _iter_headings(
    tokens: list[dict[str, Any]],
    content: str,
    cursor: list[int],
) -> Iterator[TocItem]:
    """Recursively iterate through tokens and yield heading items."""
    for token in tokens:
        heading = _extract_heading_info(token, content, cursor)
        if heading:
            yield heading

        children = token.get("children")
        if children:
            yield from _iter_headings(children, content, cursor)


def _extract_heading_info(
    token: dict[str, Any],
    content: str,
    cursor: list[int],
) -> TocItem | None:
    if token.get("type") != "heading":
        return None

    level = token.get("attrs", {}).get("level", 1)
    text = _extract_text_from_children(token.get("children", []))
    text_stripped = text.strip()

    if not text_stripped:
        return None

    heading_marker = "#" * level
    heading_line = f"{heading_marker} {text_stripped}"

    pos = content.find(heading_line, cursor[0])
    if pos == -1:
        return None

    cursor[0] = pos + len(heading_line)
    line_number = content.count("\n", 0, pos) + 1
    return TocItem(
        level=level,
        text=text_stripped,
        line_number=line_number,
        end_line=line_number,
    )


def _extract_text_from_children(children: list[Any]) -> str:
    text_parts = []
    for child in children:
        if child.get("type") == "text":
            text_parts.append(child.get("raw", ""))
        elif child.get("children"):
            text_parts.append(
                _extract_text_from_children(child["children"]),
            )
    return "".join(text_parts)


@tool(description=THESIS_TOC_DESC)
async def list_headings(
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    items = extract_toc(thesis)
    if not items:
        return (
            "No headings found in thesis. "
            "This is the complete enumeration; do not grep to re-verify."
        )

    lines: list[str] = []
    for item in items:
        marker = "#" * item.level
        span = (
            f"{item.line_number}"
            if item.line_number == item.end_line
            else f"{item.line_number}-{item.end_line}"
        )
        lines.append(f"{span}: {marker} {item.text}")
    return "\n".join(lines)

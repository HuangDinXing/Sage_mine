from collections.abc import Iterator
from typing import Any

import mistune
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from schemas.thesis.thesis import ThesisResponse

THESIS_TOC_DESC = """\
Extract the complete table of contents (TOC) from the thesis.

Use this tool when:
- Understanding the overall document structure
- Navigating to specific chapters or sections
- Checking heading hierarchy and numbering
- Verifying required sections exist (e.g., Abstract, Conclusion)

Returns a list of TocItem with {level: int, text: str, line_number: int} where:
- `level`: Heading depth (1=H1/Chapter, 2=H2/Section, etc.)
- `text`: The heading text content
- `line_number`: 1-based line position in source

Example output:
  [{level: 1, text: 'Introduction', line_number: 15}, {level: 2, text: 'Background', line_number: 23}, ...]"""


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
        description="Line number in the document (1-based)",
    )


def extract_toc(thesis: ThesisResponse) -> list[TocItem]:
    markdown = mistune.create_markdown(renderer=None)
    content = thesis.content or ""
    tokens, _ = markdown.parse(content)
    if isinstance(tokens, str):
        return []
    cursor = [0]
    return list(_iter_headings(tokens, content, cursor))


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
async def thesis_toc_tool(runtime: ToolRuntime[AgentContext]) -> list[TocItem]:
    return extract_toc(runtime.context.thesis)

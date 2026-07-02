import re
from dataclasses import dataclass
from typing import Any

import mistune
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._line_tracking import line_tracking

THESIS_IMAGE_SEARCH_DESC = """\
Returns every image in the thesis as the complete, final enumeration.

If the response reports no images, the thesis contains no images. Do not use `grep` to re-verify the absence.\
"""

_NO_IMAGES_MSG = (
    "No images found in thesis. "
    "This is the complete enumeration; do not grep to re-verify."
)

_IMAGE_LINE_TEMPLATE = "{line}: {raw}"

# Alt text may contain backslash-escaped brackets (backends escape literal
# [ and ] in figure captions), so consume "\x" pairs before a bare ] ends it.
_IMAGE_PATTERN = re.compile(r"!\[((?:\\.|[^\[\]\\])*)\]\((.*?)\)")


@dataclass
class Image:
    line_number: int
    raw: str


def _count_images(node: Any) -> int:
    if not isinstance(node, dict):
        return 0

    if node.get("type") == "image":
        return 1

    return sum(_count_images(child) for child in node.get("children") or [])


def _extract_images(content: str) -> list[Image]:
    if not content:
        return []

    markdown = mistune.create_markdown(renderer=None, plugins=[line_tracking])
    tokens, _ = markdown.parse(content)

    if isinstance(tokens, str):
        return []

    lines = content.splitlines()
    total_lines = len(lines)
    tracked = [t for t in tokens if "_line" in t]
    images: list[Image] = []

    for idx, token in enumerate(tracked):
        if _count_images(token) == 0:
            continue

        start = token["_line"]
        end = tracked[idx + 1]["_line"] - 1 if idx + 1 < len(tracked) else total_lines

        for line_no in range(start, end + 1):
            images.extend(
                Image(line_number=line_no, raw=match.group(0))
                for match in _IMAGE_PATTERN.finditer(lines[line_no - 1])
            )

    return images


def _list_images_impl(content: str) -> str:
    items = _extract_images(content)

    if not items:
        return _NO_IMAGES_MSG

    return "\n".join(
        _IMAGE_LINE_TEMPLATE.format(line=item.line_number, raw=item.raw)
        for item in items
    )


@tool(description=THESIS_IMAGE_SEARCH_DESC)
async def list_images(
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return _list_images_impl(thesis.content or "")

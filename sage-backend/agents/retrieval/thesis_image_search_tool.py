import re
from typing import Any

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext

from .helpers import build_line_starts, get_line_number

THESIS_IMAGE_SEARCH_DESC = """\
Search for all images referenced in the thesis Markdown content.

Use this tool when:
- Listing all figures/images in the document
- Checking image alt text (title) for accessibility or captions
- Verifying image paths exist or follow naming conventions
- Counting total images in the thesis

Returns a list of {title: str, image_path: str, line_number: int} where:
- `title`: Alt text from ![title](...), may be empty
- `image_path`: File path or URL from ![]( image_path )
- `line_number`: 1-based line position in the source

Limitations:
- Only detects Markdown syntax ![...](...); HTML <img> tags are NOT included
- Does not verify if the image file actually exists"""


@tool(description=THESIS_IMAGE_SEARCH_DESC)
async def thesis_image_search_tool(
    runtime: ToolRuntime[AgentContext],
) -> list[dict[str, Any]]:
    pattern = r"!\[(.*?)\]\((.*?)\)"
    content = runtime.context.thesis.content or ""
    matches = list(re.finditer(pattern, content))

    # Pre-compute line boundaries for efficient line number lookup
    line_starts = build_line_starts(content)

    return [
        {
            "title": match.group(1),
            "image_path": match.group(2),
            "line_number": get_line_number(line_starts, match.start()),
        }
        for match in matches
    ]

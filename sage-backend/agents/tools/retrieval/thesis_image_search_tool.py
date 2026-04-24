import re
from typing import Any

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext

from .helpers import build_line_starts, get_line_number

THESIS_IMAGE_SEARCH_DESC = """\
Lists every Markdown image (`![title](path)`) in the thesis with its line number.

HTML `<img>` tags are not included.\
"""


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

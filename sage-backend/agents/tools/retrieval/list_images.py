import re

from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from .helpers import build_line_starts, get_line_number

THESIS_IMAGE_SEARCH_DESC = """\
Returns every image in the thesis as the complete, final enumeration.

If the response reports no images, the thesis contains no images. Do not use `grep` to re-verify the absence.\
"""


@tool(description=THESIS_IMAGE_SEARCH_DESC)
async def list_images(
    runtime: ToolRuntime[AgentContext],
) -> str:
    pattern = r"!\[(.*?)\]\((.*?)\)"
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""
    matches = list(re.finditer(pattern, content))

    if not matches:
        return (
            "No images found in thesis. "
            "This is the complete enumeration; do not grep to re-verify."
        )

    line_starts = build_line_starts(content)
    return "\n".join(
        f"{get_line_number(line_starts, m.start())}: {m.group(0)}"
        for m in matches
    )

from typing import Any

from langchain.tools import tool
from pydantic import BaseModel, Field

from ._loader import get_image_base64

READ_IMAGE_DESC = """\
Loads an image into the conversation so you can inspect its visible content yourself (text, labels, axes, layout). For sharpness or blur questions, use `assess_image_quality` instead.\
"""

_IMAGE_LOAD_FAILED_TMPL = "Error: failed to load image '{image_url}': {error}"


class ReadImageArgs(BaseModel):
    image_url: str = Field(..., description="Path or URL of the image to read")


@tool(description=READ_IMAGE_DESC, args_schema=ReadImageArgs)
async def read_image(image_url: str) -> list[dict[str, Any]] | str:
    try:
        img = await get_image_base64(path_or_url=image_url)
    except Exception as e:
        return _IMAGE_LOAD_FAILED_TMPL.format(image_url=image_url, error=e)

    return [
        {"type": "text", "text": f"Image '{image_url}':"},
        {"type": "image_url", "image_url": {"url": img}},
    ]

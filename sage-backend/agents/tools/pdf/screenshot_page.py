import asyncio
import base64
from pathlib import Path
from typing import Any

import pymupdf
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis
from schemas.provider.provider import LLMProvider

from ._layout import parse_text_blocks
from ._pdf import get_thesis_pdf_path

SCREENSHOT_PAGE_DESC = """\
Renders one PDF page as an image you can inspect directly. Use it for visual and spatial judgments: alignment, centering, element placement, whitespace, and content cut off at page boundaries. Do NOT use it to determine font names, font sizes, or line spacing — `read_page_layout` has the exact values.

Shortlist the pages first (`search_pdf_text`, `get_page_geometry`); never sweep the document page by page. Screenshots are expensive: each one stays in the conversation and is re-sent on every later turn.

Set annotate=true to overlay numbered red boxes on the text blocks; the numbers match the b-indices returned by `read_page_layout`, so cite them when reporting visual findings.\
"""

_DPI = 200
# Long-edge render ceilings per provider — past these the vision API throws
# the extra pixels away (or bills them), so rendering higher ships detail the
# model never receives:
# - Google: Gemini splits images into 768px tiles and an A4-ratio page always
#   maps to a 2x3 grid (tile count depends only on aspect ratio), so 3*768 is
#   the delivered ceiling. Rendering up to it costs the same 6 tiles as a
#   smaller image that would be upscaled inside them — free detail.
# - OpenAI: tile models (gpt-4o/4.1) downscale the short side to 768; patch
#   models cap near 1.57MP (mini tiers) which is about this size for A4, and
#   bigger renders bill extra patches on the large gpt-5 tiers.
# - Ollama: local models (560px tiles / dynamic resolution) gain little past
#   this, and larger renders only grow VRAM use.
_MAX_EDGE_PX_BY_PROVIDER: dict[LLMProvider | None, int] = {
    LLMProvider.GOOGLE: 2304,
}
_MAX_EDGE_PX_DEFAULT = 1568
_BOX_COLOR = (1.0, 0.0, 0.0)
_BOX_WIDTH = 0.7
_LABEL_FONT_SIZE = 8.0
# Label sits just above the box's top-left corner so it does not cover the
# block's own text; when the box touches the page top, fall back to inside.
_LABEL_ABOVE_GAP = 2.0
_LABEL_INSIDE_OFFSET = 9.0
_LABEL_MIN_TOP = 12.0

_SCREENSHOT_CAPTION_TMPL = "Screenshot of page {page}:"
_ANNOTATED_CAPTION_TMPL = (
    "Screenshot of page {page} with numbered text-block boxes "
    "(indices match read_page_layout):"
)
_ERR_PAGE_OUT_OF_RANGE = "Error: page {page} is out of range [1, {total}]."
_LOAD_FAILED_TMPL = "Error: failed to screenshot page: {error}"


class ScreenshotPageArgs(BaseModel):
    page: int = Field(..., description="1-based page number")
    annotate: bool = Field(
        default=False,
        description="Overlay numbered text-block boxes",
    )


def _screenshot_page_impl(
    pdf_path: str | Path,
    page_number: int,
    *,
    annotate: bool,
    max_edge_px: int,
) -> str:
    """Render the page to a base64 PNG data URL, or return an error string."""
    with pymupdf.open(pdf_path) as doc:
        if not 1 <= page_number <= doc.page_count:
            return _ERR_PAGE_OUT_OF_RANGE.format(
                page=page_number,
                total=doc.page_count,
            )

        page = doc[page_number - 1]
        if annotate:
            # Drawn on the in-memory copy only; the document is reopened per
            # call and never saved.
            for block in parse_text_blocks(page, preview_chars=0):
                page.draw_rect(
                    pymupdf.Rect(*block.bbox),
                    color=_BOX_COLOR,
                    width=_BOX_WIDTH,
                )
                label_y = (
                    block.bbox[1] - _LABEL_ABOVE_GAP
                    if block.bbox[1] >= _LABEL_MIN_TOP
                    else block.bbox[1] + _LABEL_INSIDE_OFFSET
                )
                page.insert_text(
                    pymupdf.Point(block.bbox[0], label_y),
                    f"b{block.index}",
                    fontsize=_LABEL_FONT_SIZE,
                    color=_BOX_COLOR,
                )

        max_edge_pt = max(page.rect.width, page.rect.height)
        zoom = min(_DPI / 72, max_edge_px / max_edge_pt)
        png_bytes = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).tobytes("png")
        base64_data = base64.b64encode(png_bytes).decode("utf-8")
        return f"data:image/png;base64,{base64_data}"


@tool(description=SCREENSHOT_PAGE_DESC, args_schema=ScreenshotPageArgs)
async def screenshot_page(
    page: int,
    runtime: ToolRuntime[AgentContext],
    *,
    annotate: bool = False,
) -> list[dict[str, Any]] | str:
    try:
        assert runtime.store is not None
        thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
        pdf_path = get_thesis_pdf_path(thesis)

        provider_config = runtime.context.user_config.provider_config
        provider = provider_config.provider if provider_config else None
        max_edge_px = _MAX_EDGE_PX_BY_PROVIDER.get(provider, _MAX_EDGE_PX_DEFAULT)

        result = await asyncio.to_thread(
            _screenshot_page_impl,
            pdf_path,
            page,
            annotate=annotate,
            max_edge_px=max_edge_px,
        )
    except Exception as e:
        return _LOAD_FAILED_TMPL.format(error=e)

    if not result.startswith("data:image/"):
        return result

    caption_tmpl = _ANNOTATED_CAPTION_TMPL if annotate else _SCREENSHOT_CAPTION_TMPL
    return [
        {"type": "text", "text": caption_tmpl.format(page=page)},
        {"type": "image_url", "image_url": {"url": result}},
    ]

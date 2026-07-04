import asyncio
from pathlib import Path

import pymupdf
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._layout import parse_text_blocks
from ._pdf import get_thesis_pdf_path

READ_PAGE_LAYOUT_DESC = """\
Returns every text block on one PDF page with its exact bounding box (pt), fonts with sizes, line count, median leading (line top-to-top distance), and a text preview. Block indices (b0, b1, ...) match the numbered boxes drawn by `screenshot_page` with annotate=true.

This is the authoritative source for font names, font sizes, and line spacing (leading).\
"""

_PAGE_HEADER_TMPL = "Page {page} ({width:.0f}x{height:.0f}pt): {count} text block(s)"
_BLOCK_LINE_TMPL = (
    "b{index} bbox=({x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}) "
    "fonts=[{fonts}] lines={lines}{gap} | {preview}"
)
_NO_TEXT_MSG = (
    "Page {page} has no extractable text blocks (likely image-only); "
    "use `screenshot_page` to inspect it."
)
_ERR_PAGE_OUT_OF_RANGE = "Error: page {page} is out of range [1, {total}]."
_LOAD_FAILED_TMPL = "Error: failed to read page layout: {error}"


class ReadPageLayoutArgs(BaseModel):
    page: int = Field(..., description="1-based page number")


def _read_page_layout_impl(pdf_path: str | Path, page_number: int) -> str:
    with pymupdf.open(pdf_path) as doc:
        if not 1 <= page_number <= doc.page_count:
            return _ERR_PAGE_OUT_OF_RANGE.format(
                page=page_number,
                total=doc.page_count,
            )

        page = doc[page_number - 1]
        blocks = parse_text_blocks(page)
        if not blocks:
            return _NO_TEXT_MSG.format(page=page_number)

        lines = [
            _PAGE_HEADER_TMPL.format(
                page=page_number,
                width=page.rect.width,
                height=page.rect.height,
                count=len(blocks),
            ),
        ]
        for block in blocks:
            gap = (
                f" leading={block.median_line_gap}pt"
                if block.median_line_gap is not None
                else ""
            )
            lines.append(
                _BLOCK_LINE_TMPL.format(
                    index=block.index,
                    x0=block.bbox[0],
                    y0=block.bbox[1],
                    x1=block.bbox[2],
                    y1=block.bbox[3],
                    fonts=", ".join(block.font_summary),
                    lines=block.line_count,
                    gap=gap,
                    preview=block.text_preview,
                ),
            )
        return "\n".join(lines)


@tool(description=READ_PAGE_LAYOUT_DESC, args_schema=ReadPageLayoutArgs)
async def read_page_layout(
    page: int,
    runtime: ToolRuntime[AgentContext],
) -> str:
    try:
        assert runtime.store is not None
        thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
        pdf_path = get_thesis_pdf_path(thesis)

        return await asyncio.to_thread(_read_page_layout_impl, pdf_path, page)
    except Exception as e:
        return _LOAD_FAILED_TMPL.format(error=e)

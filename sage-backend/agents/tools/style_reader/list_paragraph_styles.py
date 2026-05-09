import asyncio
from pathlib import Path
from typing import Any

import pymupdf
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis
from schemas.thesis.thesis import ThesisResponse

READ_THESIS_STYLE_DESC = """\
Returns every paragraph in the thesis PDF with its font name, font size, and page number, as the complete, final enumeration.

If the response reports no paragraphs, the PDF contains no extractable text. Do not attempt to re-verify the absence with other tools.\
"""

TEXT_BLOCK_TYPE = 0
_TEXT_PREVIEW_MAX_LENGTH = 10


class ParagraphStyle(BaseModel):
    text: str = Field(..., description="段落文字預覽(最多10字, 超過則截斷為'...')")
    font_summary: list[str] = Field(
        default_factory=list,
        description="段落中使用的字體名稱列表 (格式: '字體名稱 (字體大小pt)')",
    )
    page_number: int = Field(..., ge=1, description="段落所在的頁碼(1-based)")


class ThesisStyle(BaseModel):
    paragraphs: list[ParagraphStyle] = Field(
        default_factory=list,
        description="文件中所有段落的讀取結果",
    )


def read_thesis_style(file_path: str | Path) -> ThesisStyle:
    """Read entire PDF file and extract all paragraph information."""
    file_path = Path(file_path)

    if not file_path.exists():
        msg = f"PDF 檔案不存在: {file_path}"
        raise FileNotFoundError(msg)

    try:
        with pymupdf.open(file_path) as doc:
            all_paragraphs = [
                para
                for page_number, page in enumerate(doc, start=1)
                for para in read_page(page, page_number)
            ]
    except FileNotFoundError:
        raise
    except Exception as e:
        msg = f"無法讀取 PDF 檔案 {file_path}: {e}"
        raise ValueError(msg) from e

    return ThesisStyle(paragraphs=all_paragraphs)


def read_page(page: pymupdf.Page, page_number: int) -> list[ParagraphStyle]:
    """Read a single page and extract all paragraphs via PyMuPDF blocks."""
    text_dict = page.get_text("dict")

    paragraphs: list[ParagraphStyle] = []
    for block in text_dict.get("blocks", []):
        if block.get("type") != TEXT_BLOCK_TYPE:
            continue

        paragraph = build_paragraph(block, page_number)
        if paragraph is not None:
            paragraphs.append(paragraph)

    return paragraphs


def build_paragraph(
    block: dict[str, Any],
    page_number: int,
) -> ParagraphStyle | None:
    """Build a ParagraphStyle from a PyMuPDF text block."""
    text_parts: list[str] = []
    font_keys: set[str] = set()

    for line in block.get("lines", []):
        for span in line.get("spans", []):
            span_text = span.get("text", "")
            if span_text:
                text_parts.append(span_text)
            font = span.get("font", "Unknown")
            size = span.get("size", 0.0)
            font_keys.add(f"{font} ({round(size)}pt)")

    if not text_parts:
        return None

    joined = " ".join(text_parts)
    preview = (
        joined
        if len(joined) <= _TEXT_PREVIEW_MAX_LENGTH
        else joined[:_TEXT_PREVIEW_MAX_LENGTH] + "..."
    )

    return ParagraphStyle(
        text=preview,
        font_summary=sorted(font_keys),
        page_number=page_number,
    )


def get_thesis_pdf_path(thesis: ThesisResponse) -> str:
    if thesis.pdf_path is None:
        msg = "Without a PDF of the thesis."
        raise ValueError(msg)

    pdf_path = thesis.absolute_pdf_path
    if not pdf_path or not Path(pdf_path).exists():
        msg = "Cannot find the PDF of the thesis."
        raise FileNotFoundError(msg)

    return pdf_path


@tool(description=READ_THESIS_STYLE_DESC)
async def list_paragraph_styles(
    runtime: ToolRuntime[AgentContext],
) -> str:
    try:
        assert runtime.store is not None
        thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
        pdf_path = get_thesis_pdf_path(thesis)

        style = await asyncio.to_thread(read_thesis_style, pdf_path)
    except Exception as e:
        return f"Error: failed to read thesis style: {e!s}"

    if not style.paragraphs:
        return (
            "No paragraphs found in PDF. "
            "This is the complete enumeration; do not re-verify."
        )

    return "\n".join(
        f"p{p.page_number} [{', '.join(p.font_summary)}]: {p.text}"
        for p in style.paragraphs
    )

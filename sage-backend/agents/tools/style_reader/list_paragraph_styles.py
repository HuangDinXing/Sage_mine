import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pymupdf
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._pdf import get_thesis_pdf_path

READ_THESIS_STYLE_DESC = """\
Returns every paragraph in the thesis PDF with its font name, font size, and page number, as the complete, final enumeration.

If the response reports no paragraphs, the PDF contains no extractable text. Do not attempt to re-verify the absence with other tools.\
"""

_TEXT_BLOCK_TYPE = 0
_TEXT_PREVIEW_MAX_LENGTH = 10

_NO_PARAGRAPHS_MSG = (
    "No paragraphs found in PDF. "
    "This is the complete enumeration; do not re-verify."
)
_PARAGRAPH_LINE_TMPL = "p{page_number} [{fonts}]: {text}"
_LOAD_FAILED_TMPL = "Error: failed to read thesis style: {error}"
_PDF_OPEN_FAILED_TMPL = "無法讀取 PDF 檔案 {pdf_path}: {error}"
_PDF_NOT_FOUND_TMPL = "PDF 檔案不存在: {pdf_path}"


@dataclass
class Paragraph:
    text: str
    font_summary: list[str] = field(default_factory=list)
    page_number: int = 1


def _build_paragraph(
    block: dict[str, Any],
    page_number: int,
) -> Paragraph | None:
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

    return Paragraph(
        text=preview,
        font_summary=sorted(font_keys),
        page_number=page_number,
    )


def _read_page(page: pymupdf.Page, page_number: int) -> list[Paragraph]:
    text_dict = page.get_text("dict")

    paragraphs: list[Paragraph] = []
    for block in text_dict.get("blocks", []):
        if block.get("type") != _TEXT_BLOCK_TYPE:
            continue

        paragraph = _build_paragraph(block, page_number)
        if paragraph is not None:
            paragraphs.append(paragraph)

    return paragraphs


def _extract_paragraphs(pdf_path: str | Path) -> list[Paragraph]:
    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        msg = _PDF_NOT_FOUND_TMPL.format(pdf_path=pdf_path)
        raise FileNotFoundError(msg)

    try:
        with pymupdf.open(pdf_path) as doc:
            return [
                para
                for page_number, page in enumerate(doc, start=1)
                for para in _read_page(page, page_number)
            ]
    except FileNotFoundError:
        raise
    except Exception as e:
        msg = _PDF_OPEN_FAILED_TMPL.format(pdf_path=pdf_path, error=e)
        raise ValueError(msg) from e


def _list_paragraph_styles_impl(pdf_path: str | Path) -> str:
    paragraphs = _extract_paragraphs(pdf_path)

    if not paragraphs:
        return _NO_PARAGRAPHS_MSG

    return "\n".join(
        _PARAGRAPH_LINE_TMPL.format(
            page_number=p.page_number,
            fonts=", ".join(p.font_summary),
            text=p.text,
        )
        for p in paragraphs
    )


@tool(description=READ_THESIS_STYLE_DESC)
async def list_paragraph_styles(
    runtime: ToolRuntime[AgentContext],
) -> str:
    try:
        assert runtime.store is not None
        thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
        pdf_path = get_thesis_pdf_path(thesis)

        return await asyncio.to_thread(_list_paragraph_styles_impl, pdf_path)
    except Exception as e:
        return _LOAD_FAILED_TMPL.format(error=e)

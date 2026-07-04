import asyncio
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._pdf import compress_page_ranges, get_thesis_pdf_path

GET_DOCUMENT_SUMMARY_DESC = """\
Returns document-level PDF facts: page count, page sizes with counts, PDF metadata (title, author, creator, producer, dates), and an exhaustive list of every font used with the pages it appears on.

Use this first for whole-document rules (allowed fonts, page size); drill into single pages with `read_page_layout`.\
"""

_METADATA_KEYS = ("title", "author", "creator", "producer", "creationDate", "modDate")
_MAX_PAGE_SEGMENTS = 15

_LOAD_FAILED_TMPL = "Error: failed to read document summary: {error}"


def _get_document_summary_impl(pdf_path: str | Path) -> str:
    with pymupdf.open(pdf_path) as doc:
        size_counts: Counter[str] = Counter()
        font_pages: defaultdict[str, list[int]] = defaultdict(list)

        for page_number, page in enumerate(doc, start=1):
            size_counts[f"{page.rect.width:.0f}x{page.rect.height:.0f}pt"] += 1
            basefonts = {font[3] for font in page.get_fonts()}
            for basefont in sorted(basefonts):
                font_pages[basefont].append(page_number)

        lines = [f"Pages: {doc.page_count}"]

        sizes = ", ".join(
            f"{size} x{count}" for size, count in size_counts.most_common()
        )
        lines.append(f"Page sizes: {sizes}")

        metadata = doc.metadata or {}
        rendered_metadata = ", ".join(
            f"{key}='{metadata[key]}'" for key in _METADATA_KEYS if metadata.get(key)
        )
        lines.append(f"Metadata: {rendered_metadata or '(empty)'}")

        if font_pages:
            lines.append("Fonts (basefont: pages):")
            lines.extend(
                f"- {basefont}: {compress_page_ranges(pages, _MAX_PAGE_SEGMENTS)}"
                for basefont, pages in sorted(font_pages.items())
            )
        else:
            lines.append("Fonts: none referenced (no extractable text layer).")

        return "\n".join(lines)


@tool(description=GET_DOCUMENT_SUMMARY_DESC)
async def get_document_summary(
    runtime: ToolRuntime[AgentContext],
) -> str:
    try:
        assert runtime.store is not None
        thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
        pdf_path = get_thesis_pdf_path(thesis)

        return await asyncio.to_thread(_get_document_summary_impl, pdf_path)
    except Exception as e:
        return _LOAD_FAILED_TMPL.format(error=e)

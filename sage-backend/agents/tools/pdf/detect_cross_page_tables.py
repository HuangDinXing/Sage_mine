"""Detect tables in a thesis PDF that span a page boundary (rule B-7).

A table is cross-page when its first part is cut off at the page's body bottom
and its continuation resumes at the next page's body top. The body edges are
learned from the PDF's own text layout (see _learn_body_margins) rather than
assumed, so detection adapts to the document's margins without tuning.
"""

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._pdf import get_thesis_pdf_path

DETECT_CROSS_PAGE_TABLES_DESC = """\
Returns every table in the thesis PDF that spans a page boundary, as the complete, final enumeration.

If the response reports no cross-page tables, the PDF has none. Do not attempt to re-verify the absence with other tools.\
"""

_X_TOLERANCE: float = 10.0
_COL_WIDTH_TOLERANCE: float = 5.0

# Fallback body margins (as a fraction of page height) used only when the PDF has
# no usable text layer to learn from, e.g. a scanned/image-only document.
_EDGE_MARGIN_RATIO: float = 0.15

# Ignore the running-header / footer / page-number band at the very top and
# bottom of each page when learning where the body text region begins and ends.
_HEADER_FOOTER_BAND_RATIO: float = 0.06

# Slack allowed when testing whether a table "reaches" a learned body edge, to
# absorb the gap between a table's bounding box and the deepest/topmost text line.
_FLUSH_TOLERANCE_RATIO: float = 0.03

# block_type value for text blocks in page.get_text("blocks").
_TEXT_BLOCK_TYPE: int = 0
# Folios (page numbers) are short; longer numeric-looking text is treated as body.
_MAX_FOLIO_CHARS: int = 12

_NO_CROSS_PAGE_TMPL = (
    "No cross-page tables found in PDF (scanned {total} table(s) total). "
    "This is the complete enumeration; do not re-verify."
)
_CROSS_PAGE_LINE_TMPL = "p{start_page}-{end_page}: {description}"
_CROSS_PAGE_DESC_TMPL = "跨頁表格 (第 {start_page}-{end_page} 頁, {col_count} 欄)"
_FOOTER_TMPL = "({matched} cross-page tables out of {total} total)"
_LOAD_FAILED_TMPL = "Error: failed to detect cross-page tables: {error}"
_PDF_NOT_FOUND_TMPL = "PDF 檔案不存在: {pdf_path}"
_PDF_OPEN_FAILED_TMPL = "無法開啟 PDF 檔案 {pdf_path}: {error}"


@dataclass
class TableInfo:
    page: int
    bbox: tuple[float, float, float, float]
    col_count: int
    row_count: int
    col_positions: list[float] = field(default_factory=list)


@dataclass
class CrossPageElement:
    start_page: int
    end_page: int
    description: str = ""


def _extract_col_positions(table: pymupdf.table.Table) -> list[float]:
    if not getattr(table, "cells", None):
        return []

    x_coords: set[float] = set()
    for cell in table.cells:
        if cell:
            x_coords.add(cell[0])
            x_coords.add(cell[2])

    return sorted(x_coords)


def _extract_all_tables(doc: pymupdf.Document) -> list[TableInfo]:
    result: list[TableInfo] = []
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        result.extend(
            TableInfo(
                page=page_num + 1,
                bbox=tuple(table.bbox),
                col_count=table.col_count,
                row_count=table.row_count,
                col_positions=_extract_col_positions(table),
            )
            for table in page.find_tables()
        )
    return result


def _is_folio_text(text: str) -> bool:
    """Return True for short page-number-like text (digits or roman numerals).

    Folios sit in the bottom (or top) margin and must not be mistaken for body
    content when learning where the text region ends.
    """
    core = text.strip().strip(".-–—()[] ")
    if not core or len(core) > _MAX_FOLIO_CHARS:
        return False
    return core.isdigit() or all(c in "ivxlcdmIVXLCDM" for c in core)


def _page_body_bounds_ratio(page: pymupdf.Page) -> tuple[float, float] | None:
    """Return (top_ratio, bottom_ratio) of the page's body text region.

    Ratios are relative to page height so they can be aggregated across pages of
    differing size. Header/footer bands and isolated page-number blocks are
    excluded. Returns None when the page has no usable body text.
    """
    height = page.rect.height
    if height <= 0:
        return None

    band = height * _HEADER_FOOTER_BAND_RATIO
    tops: list[float] = []
    bottoms: list[float] = []
    for block in page.get_text("blocks"):
        # "blocks" yields (x0, y0, x1, y1, text, block_no, block_type).
        _x0, y0, _x1, y1, text, _no, block_type = block
        if block_type != _TEXT_BLOCK_TYPE:
            continue
        if not text or not text.strip() or _is_folio_text(text):
            continue
        if y1 <= band or y0 >= height - band:  # lives entirely in header/footer
            continue
        tops.append(y0)
        bottoms.append(y1)

    if not tops:
        return None
    return min(tops) / height, max(bottoms) / height


def _learn_body_margins(doc: pymupdf.Document) -> tuple[float, float]:
    """Learn (top_ratio, bottom_ratio) of the document's body text region.

    The top ratio is the highest any body text starts across pages and the bottom
    ratio is the lowest any body text ends, i.e. the true text-region edges of a
    full page. Falls back to the fixed edge margin when no page yields usable text
    (e.g. an image-only scanned PDF).
    """
    tops: list[float] = []
    bottoms: list[float] = []
    for page_num in range(len(doc)):
        bounds = _page_body_bounds_ratio(doc.load_page(page_num))
        if bounds is not None:
            tops.append(bounds[0])
            bottoms.append(bounds[1])

    if not tops:
        return _EDGE_MARGIN_RATIO, 1.0 - _EDGE_MARGIN_RATIO
    return min(tops), max(bottoms)


def _columns_aligned(
    cols1: list[float],
    cols2: list[float],
    col_width_tolerance: float = _COL_WIDTH_TOLERANCE,
) -> bool:
    if len(cols1) != len(cols2):
        return False

    return all(
        abs(c1 - c2) <= col_width_tolerance for c1, c2 in zip(cols1, cols2, strict=True)
    )


def _is_cross_page_table(
    tbl1: TableInfo,
    tbl2: TableInfo,
    x_tolerance: float = _X_TOLERANCE,
    col_width_tolerance: float = _COL_WIDTH_TOLERANCE,
) -> bool:
    if tbl1.col_count != tbl2.col_count:
        return False

    if abs(tbl1.bbox[0] - tbl2.bbox[0]) > x_tolerance:
        return False

    if tbl1.col_positions and tbl2.col_positions:
        return _columns_aligned(
            tbl1.col_positions,
            tbl2.col_positions,
            col_width_tolerance,
        )

    # No per-column positions available: fall back to matching column count and
    # left-edge alignment alone (both already checked above).
    return True


def _find_matching_tables(
    current_page_tables: list[TableInfo],
    next_page_tables: list[TableInfo],
    page_height: float,
    top_margin_ratio: float = _EDGE_MARGIN_RATIO,
    bottom_margin_ratio: float = 1.0 - _EDGE_MARGIN_RATIO,
) -> list[tuple[TableInfo, TableInfo]]:
    matches: list[tuple[TableInfo, TableInfo]] = []
    flush_tolerance = page_height * _FLUSH_TOLERANCE_RATIO
    bottom_threshold = page_height * bottom_margin_ratio - flush_tolerance
    top_threshold = page_height * top_margin_ratio + flush_tolerance

    for curr_tbl in current_page_tables:
        # Current table must reach the body's bottom edge; if it ends higher
        # (blank space or other content remains below it) it did not overflow, so
        # it cannot be cross-page.
        if curr_tbl.bbox[3] < bottom_threshold:
            continue

        for next_tbl in next_page_tables:
            # Continuation must start at the body's top edge. A new captioned
            # table fails this because its caption sits above the grid.
            if next_tbl.bbox[1] > top_threshold:
                continue

            if _is_cross_page_table(curr_tbl, next_tbl):
                matches.append((curr_tbl, next_tbl))

    return matches


def _find_cross_page_tables(
    tables: list[TableInfo],
    doc: pymupdf.Document,
) -> list[CrossPageElement]:
    tables_by_page: dict[int, list[TableInfo]] = defaultdict(list)
    for tbl in tables:
        tables_by_page[tbl.page].append(tbl)

    # Only a page whose immediate successor also holds a table can host a
    # cross-page table; with no such pair, skip the whole-document margin scan.
    candidate_pages = [p for p in sorted(tables_by_page) if p + 1 in tables_by_page]
    if not candidate_pages:
        return []

    top_margin_ratio, bottom_margin_ratio = _learn_body_margins(doc)

    cross_page_elements: list[CrossPageElement] = []
    for page_num in candidate_pages:
        next_page = page_num + 1
        page_height = doc.load_page(page_num - 1).rect.height
        matches = _find_matching_tables(
            tables_by_page[page_num],
            tables_by_page[next_page],
            page_height,
            top_margin_ratio,
            bottom_margin_ratio,
        )

        cross_page_elements.extend(
            CrossPageElement(
                start_page=page_num,
                end_page=next_page,
                description=_CROSS_PAGE_DESC_TMPL.format(
                    start_page=page_num,
                    end_page=next_page,
                    col_count=curr_tbl.col_count,
                ),
            )
            for curr_tbl, _next_tbl in matches
        )

    return cross_page_elements


def _detect_cross_page_tables_impl(pdf_path: str | Path) -> str:
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        msg = _PDF_NOT_FOUND_TMPL.format(pdf_path=pdf_path)
        raise FileNotFoundError(msg)

    try:
        doc = pymupdf.open(pdf_path)
    except Exception as e:
        msg = _PDF_OPEN_FAILED_TMPL.format(pdf_path=pdf_path, error=e)
        raise ValueError(msg) from e

    try:
        all_tables = _extract_all_tables(doc)
        cross_page_tables = _find_cross_page_tables(all_tables, doc)
    finally:
        doc.close()

    total_tables = len(all_tables)
    if not cross_page_tables:
        return _NO_CROSS_PAGE_TMPL.format(total=total_tables)

    body = "\n".join(
        _CROSS_PAGE_LINE_TMPL.format(
            start_page=t.start_page,
            end_page=t.end_page,
            description=t.description,
        )
        for t in cross_page_tables
    )
    footer = _FOOTER_TMPL.format(matched=len(cross_page_tables), total=total_tables)
    return f"{body}\n{footer}"


@tool(description=DETECT_CROSS_PAGE_TABLES_DESC)
async def detect_cross_page_tables(
    runtime: ToolRuntime[AgentContext],
) -> str:
    try:
        assert runtime.store is not None
        thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
        pdf_path = get_thesis_pdf_path(thesis)

        return await asyncio.to_thread(_detect_cross_page_tables_impl, pdf_path)
    except Exception as e:
        return _LOAD_FAILED_TMPL.format(error=e)

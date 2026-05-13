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

_BOTTOM_BAND_RATIO = 0.7
_TOP_BAND_RATIO = 0.3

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
    bbox_start: tuple[float, float, float, float]
    bbox_end: tuple[float, float, float, float]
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

    return True


def _find_matching_tables(
    current_page_tables: list[TableInfo],
    next_page_tables: list[TableInfo],
    page_height: float,
    x_tolerance: float = _X_TOLERANCE,
    col_width_tolerance: float = _COL_WIDTH_TOLERANCE,
) -> list[tuple[TableInfo, TableInfo]]:
    matches: list[tuple[TableInfo, TableInfo]] = []
    bottom_threshold = page_height * _BOTTOM_BAND_RATIO
    top_threshold = page_height * _TOP_BAND_RATIO

    for curr_tbl in current_page_tables:
        if curr_tbl.bbox[3] < bottom_threshold:
            continue

        for next_tbl in next_page_tables:
            if next_tbl.bbox[1] > top_threshold:
                continue

            if _is_cross_page_table(
                curr_tbl, next_tbl, x_tolerance, col_width_tolerance
            ):
                matches.append((curr_tbl, next_tbl))

    return matches


def _find_cross_page_tables(
    tables: list[TableInfo],
    doc: pymupdf.Document,
    x_tolerance: float = _X_TOLERANCE,
    col_width_tolerance: float = _COL_WIDTH_TOLERANCE,
) -> list[CrossPageElement]:
    cross_page_elements: list[CrossPageElement] = []

    tables_by_page: dict[int, list[TableInfo]] = defaultdict(list)
    for tbl in tables:
        tables_by_page[tbl.page].append(tbl)

    for page_num in sorted(tables_by_page.keys()):
        next_page = page_num + 1
        if next_page not in tables_by_page:
            continue

        page_height = doc.load_page(page_num - 1).rect.height
        matches = _find_matching_tables(
            tables_by_page[page_num],
            tables_by_page[next_page],
            page_height,
            x_tolerance,
            col_width_tolerance,
        )

        cross_page_elements.extend(
            CrossPageElement(
                start_page=page_num,
                end_page=next_page,
                bbox_start=curr_tbl.bbox,
                bbox_end=next_tbl.bbox,
                description=_CROSS_PAGE_DESC_TMPL.format(
                    start_page=page_num,
                    end_page=next_page,
                    col_count=curr_tbl.col_count,
                ),
            )
            for curr_tbl, next_tbl in matches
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

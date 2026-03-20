import asyncio
from collections import defaultdict
from enum import Enum
from pathlib import Path
from typing import Any

import pymupdf
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from schemas.thesis.thesis import ThesisResponse


class ElementType(str, Enum):
    IMAGE = "image"
    TABLE = "table"


class CrossPageElement(BaseModel):
    element_type: ElementType = Field(..., description="元素類型 (image/table)")
    start_page: int = Field(..., ge=1, description="起始頁碼 (1-based)")
    end_page: int = Field(..., ge=1, description="結束頁碼 (1-based)")
    bbox_start: tuple[float, float, float, float] = Field(
        ...,
        description="起始頁的邊界框 (x0, y0, x1, y1)",
    )
    bbox_end: tuple[float, float, float, float] = Field(
        ...,
        description="結束頁的邊界框 (x0, y0, x1, y1)",
    )
    description: str = Field(
        default="",
        description="元素描述 (如表格標題或圖片說明)",
    )


class TableInfo(BaseModel):
    page: int = Field(..., ge=1, description="表格所在頁碼 (1-based)")
    bbox: tuple[float, float, float, float] = Field(
        ...,
        description="表格邊界框 (x0, y0, x1, y1)",
    )
    col_count: int = Field(..., ge=1, description="表格欄位數量")
    row_count: int = Field(..., ge=1, description="表格列數")
    col_positions: list[float] = Field(
        default_factory=list,
        description="欄位的 x 座標位置列表",
    )


DEFAULT_X_TOLERANCE: float = 10.0
DEFAULT_COL_WIDTH_TOLERANCE: float = 5.0

DETECT_CROSS_PAGE_TABLES_DESC = """\
Detect tables that are split across page boundaries in the PDF.

Use this tool when:
- Checking for layout issues where tables are cut between pages
- Validating PDF formatting quality before submission
- Identifying tables that need repositioning or splitting with proper headers

Returns {cross_page_tables: list, total_tables: int, cross_page_table_count: int} where:
- `cross_page_tables`: Details of each problematic table (location, pages spanned)
- `total_tables`: Total number of tables detected in the PDF
- `cross_page_table_count`: Number of tables spanning multiple pages

Requirements:
- Thesis must have a valid `pdf_path` set
- The PDF file must exist at the specified path

Cross-page tables may be acceptable if properly formatted with repeated headers."""


def _get_thesis_pdf_path(thesis: ThesisResponse) -> str:
    if thesis.pdf_path is None:
        msg = "Without a PDF of the thesis."
        raise ValueError(msg)

    pdf_path = thesis.absolute_pdf_path
    if not pdf_path or not Path(pdf_path).exists():
        msg = "Cannot find the PDF of the thesis."
        raise FileNotFoundError(msg)

    return pdf_path


def _extract_col_positions(table: pymupdf.table.Table) -> list[float]:
    """從表格中提取欄位的 x 座標位置

    Args:
        table: PyMuPDF 表格物件

    Returns:
        欄位的 x 座標位置列表
    """
    col_positions: list[float] = []

    if hasattr(table, "cells") and table.cells:
        x_coords: set[float] = set()
        for cell in table.cells:
            if cell:
                x_coords.add(cell[0])  # x0
                x_coords.add(cell[2])  # x1
        col_positions = sorted(x_coords)

    return col_positions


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
    col_width_tolerance: float = DEFAULT_COL_WIDTH_TOLERANCE,
) -> bool:
    if len(cols1) != len(cols2):
        return False

    for c1, c2 in zip(cols1, cols2, strict=True):
        if abs(c1 - c2) > col_width_tolerance:
            return False

    return True


def _is_cross_page_table(
    tbl1: TableInfo,
    tbl2: TableInfo,
    x_tolerance: float = DEFAULT_X_TOLERANCE,
    col_width_tolerance: float = DEFAULT_COL_WIDTH_TOLERANCE,
) -> bool:
    """判斷兩個表格是否為同一個跨頁表格

    判斷條件:
    1. 欄位數量相同
    2. 水平位置對齊 (表格左邊界 x0 相近)
    3. 欄位位置對齊 (如果有欄位位置資訊)

    Args:
        tbl1: 第一頁的表格
        tbl2: 第二頁的表格
        x_tolerance: 水平位置對齊容差 (像素)
        col_width_tolerance: 欄位寬度容差 (像素)

    Returns:
        是否為跨頁表格
    """
    # 條件 1: 欄位數量相同
    if tbl1.col_count != tbl2.col_count:
        return False

    # 條件 2: 水平位置對齊 (左邊界)
    x_aligned = abs(tbl1.bbox[0] - tbl2.bbox[0]) <= x_tolerance

    if not x_aligned:
        return False

    # 條件 3: 欄位位置對齊 (如果有資訊)
    if tbl1.col_positions and tbl2.col_positions:
        return _columns_aligned(
            tbl1.col_positions,
            tbl2.col_positions,
            col_width_tolerance,
        )

    # 如果沒有欄位位置資訊, 僅依賴條件 1 和 2
    return True


def _find_matching_tables(
    current_page_tables: list[TableInfo],
    next_page_tables: list[TableInfo],
    page_height: float,
    x_tolerance: float = DEFAULT_X_TOLERANCE,
    col_width_tolerance: float = DEFAULT_COL_WIDTH_TOLERANCE,
) -> list[tuple[TableInfo, TableInfo]]:
    """找出當前頁和下一頁中匹配的跨頁表格對

    Args:
        current_page_tables: 當前頁的表格列表
        next_page_tables: 下一頁的表格列表
        page_height: 頁面高度
        x_tolerance: 水平位置對齊容差 (像素)
        col_width_tolerance: 欄位寬度容差 (像素)

    Returns:
        匹配的表格對列表
    """
    matches: list[tuple[TableInfo, TableInfo]] = []

    for curr_tbl in current_page_tables:
        # 檢查是否在頁面底部 (底部 30% 區域, 表格通常較大)
        if curr_tbl.bbox[3] < page_height * 0.7:
            continue

        for next_tbl in next_page_tables:
            # 檢查是否在頁面頂部 (頂部 30% 區域)
            if next_tbl.bbox[1] > page_height * 0.3:
                continue

            if _is_cross_page_table(
                curr_tbl,
                next_tbl,
                x_tolerance,
                col_width_tolerance,
            ):
                matches.append((curr_tbl, next_tbl))

    return matches


def _find_cross_page_tables(
    tables: list[TableInfo],
    doc: pymupdf.Document,
    x_tolerance: float = DEFAULT_X_TOLERANCE,
    col_width_tolerance: float = DEFAULT_COL_WIDTH_TOLERANCE,
) -> list[CrossPageElement]:
    """找出跨頁的表格

    跨頁判斷邏輯:
    1. 相鄰頁面 (page N 和 page N+1) 都有表格
    2. 兩個表格的欄位數量相同
    3. 欄位位置對齊 (x 座標相近)

    Args:
        tables: 所有表格資訊
        doc: PyMuPDF 文件物件
        x_tolerance: 水平位置對齊容差 (像素)
        col_width_tolerance: 欄位寬度容差 (像素)

    Returns:
        跨頁表格元素列表
    """
    cross_page_elements: list[CrossPageElement] = []

    # 按頁碼分組
    tables_by_page: dict[int, list[TableInfo]] = defaultdict(list)
    for tbl in tables:
        tables_by_page[tbl.page].append(tbl)

    # 檢查相鄰頁面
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

        for curr_tbl, next_tbl in matches:
            cross_page_elements.append(
                CrossPageElement(
                    element_type=ElementType.TABLE,
                    start_page=page_num,
                    end_page=next_page,
                    bbox_start=curr_tbl.bbox,
                    bbox_end=next_tbl.bbox,
                    description=f"跨頁表格 (第 {page_num}-{next_page} 頁, {curr_tbl.col_count} 欄)",
                ),
            )

    return cross_page_elements


def detect_cross_page_tables(
    pdf_path: str | Path,
    x_tolerance: float = DEFAULT_X_TOLERANCE,
    col_width_tolerance: float = DEFAULT_COL_WIDTH_TOLERANCE,
) -> tuple[list[CrossPageElement], int]:
    """偵測 PDF 中的跨頁表格

    Args:
        pdf_path: PDF 檔案路徑
        x_tolerance: 水平位置對齊容差 (像素)
        col_width_tolerance: 欄位寬度容差 (像素)

    Returns:
        tuple: (跨頁表格列表, 表格總數)

    Raises:
        FileNotFoundError: 當 PDF 檔案不存在時
        ValueError: 當檔案無法開啟時
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        msg = f"PDF 檔案不存在: {pdf_path}"
        raise FileNotFoundError(msg)

    try:
        doc = pymupdf.open(pdf_path)
    except Exception as e:
        msg = f"無法開啟 PDF 檔案 {pdf_path}: {e}"
        raise ValueError(msg) from e

    try:
        all_tables = _extract_all_tables(doc)
        total_tables = len(all_tables)
        cross_page_tables = _find_cross_page_tables(
            all_tables,
            doc,
            x_tolerance,
            col_width_tolerance,
        )
        return cross_page_tables, total_tables
    finally:
        doc.close()


@tool(description=DETECT_CROSS_PAGE_TABLES_DESC)
async def detect_cross_page_tables_tool(
    runtime: ToolRuntime[AgentContext],
) -> dict[str, Any] | str:
    try:
        pdf_path = _get_thesis_pdf_path(runtime.context.thesis)

        cross_page_tables, total_tables = await asyncio.to_thread(detect_cross_page_tables, pdf_path)

        return {
            "cross_page_tables": cross_page_tables,
            "total_tables": total_tables,
            "cross_page_table_count": len(cross_page_tables),
        }
    except Exception as e:
        return f"Failed to detect cross-page tables: {e!s}"

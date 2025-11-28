"""使用 PyMuPDF 偵測 PDF 中表格是否跨頁"""

from pathlib import Path

import pymupdf

from .cross_page_models import (
    CrossPageElement,
    ElementType,
    TableInfo,
)


class TableCrossPageDetector:
    """表格跨頁偵測器

    使用 PyMuPDF 分析 PDF 中的表格, 判斷是否有跨頁的情況.
    跨頁判斷邏輯: 同一個表格同時存在於相鄰的兩頁.
    """

    def __init__(
        self,
        x_tolerance: float = 10.0,
        col_width_tolerance: float = 5.0,
    ) -> None:
        """初始化表格跨頁偵測器

        Args:
            x_tolerance: 水平位置對齊容差 (像素)
            col_width_tolerance: 欄位寬度容差 (像素)
        """
        self.x_tolerance = x_tolerance
        self.col_width_tolerance = col_width_tolerance

    def detect(self, pdf_path: str | Path) -> tuple[list[CrossPageElement], int]:
        """偵測 PDF 中的跨頁表格

        Args:
            pdf_path: PDF 檔案路徑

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
            # 收集所有頁面的表格資訊
            all_tables = self._extract_all_tables(doc)
            total_tables = len(all_tables)

            # 偵測跨頁表格
            cross_page_tables = self._find_cross_page_tables(all_tables, doc)

            return cross_page_tables, total_tables
        finally:
            doc.close()

    def _extract_all_tables(self, doc: pymupdf.Document) -> list[TableInfo]:
        """提取所有頁面的表格資訊

        Args:
            doc: PyMuPDF 文件物件

        Returns:
            所有表格的資訊列表
        """
        all_tables: list[TableInfo] = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 使用 find_tables 偵測表格
            tables = page.find_tables()

            for table in tables:
                bbox = table.bbox
                col_count = table.col_count
                row_count = table.row_count

                # 提取欄位的 x 座標位置
                col_positions = self._extract_col_positions(table)

                table_info = TableInfo(
                    page=page_num + 1,  # 轉為 1-based
                    bbox=(bbox[0], bbox[1], bbox[2], bbox[3]),
                    col_count=col_count,
                    row_count=row_count,
                    col_positions=col_positions,
                )
                all_tables.append(table_info)

        return all_tables

    def _extract_col_positions(self, table: pymupdf.table.Table) -> list[float]:
        """從表格中提取欄位的 x 座標位置

        Args:
            table: PyMuPDF 表格物件

        Returns:
            欄位的 x 座標位置列表
        """
        col_positions: list[float] = []

        # 使用表格的 cells 來推斷欄位位置
        if hasattr(table, "cells") and table.cells:
            x_coords: set[float] = set()
            for cell in table.cells:
                if cell:
                    x_coords.add(cell[0])  # x0
                    x_coords.add(cell[2])  # x1
            col_positions = sorted(x_coords)

        return col_positions

    def _find_cross_page_tables(
        self,
        tables: list[TableInfo],
        doc: pymupdf.Document,
    ) -> list[CrossPageElement]:
        """找出跨頁的表格

        跨頁判斷邏輯:
        1. 相鄰頁面 (page N 和 page N+1) 都有表格
        2. 兩個表格的欄位數量相同
        3. 欄位位置對齊 (x 座標相近)

        Args:
            tables: 所有表格資訊
            doc: PyMuPDF 文件物件

        Returns:
            跨頁表格元素列表
        """
        cross_page_elements: list[CrossPageElement] = []

        # 按頁碼分組
        tables_by_page: dict[int, list[TableInfo]] = {}
        for tbl in tables:
            if tbl.page not in tables_by_page:
                tables_by_page[tbl.page] = []
            tables_by_page[tbl.page].append(tbl)

        # 追蹤已處理的表格對
        processed_pairs: set[tuple[int, int, int, int]] = set()

        # 檢查相鄰頁面
        for page_num in sorted(tables_by_page.keys()):
            next_page = page_num + 1
            if next_page not in tables_by_page:
                continue

            page_height = doc[page_num - 1].rect.height
            matches = self._find_matching_tables(
                tables_by_page[page_num],
                tables_by_page[next_page],
                page_height,
            )

            for idx, (curr_tbl, next_tbl) in enumerate(matches):
                pair_key = (page_num, next_page, id(curr_tbl), idx)
                if pair_key not in processed_pairs:
                    processed_pairs.add(pair_key)
                    element = CrossPageElement(
                        element_type=ElementType.TABLE,
                        start_page=page_num,
                        end_page=next_page,
                        bbox_start=curr_tbl.bbox,
                        bbox_end=next_tbl.bbox,
                        description=f"跨頁表格 (第 {page_num}-{next_page} 頁, {curr_tbl.col_count} 欄)",
                    )
                    cross_page_elements.append(element)

        return cross_page_elements

    def _find_matching_tables(
        self,
        current_page_tables: list[TableInfo],
        next_page_tables: list[TableInfo],
        page_height: float,
    ) -> list[tuple[TableInfo, TableInfo]]:
        """找出當前頁和下一頁中匹配的跨頁表格對

        Args:
            current_page_tables: 當前頁的表格列表
            next_page_tables: 下一頁的表格列表
            page_height: 頁面高度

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

                if self._is_cross_page_table(curr_tbl, next_tbl):
                    matches.append((curr_tbl, next_tbl))

        return matches

    def _is_cross_page_table(
        self,
        tbl1: TableInfo,
        tbl2: TableInfo,
    ) -> bool:
        """判斷兩個表格是否為同一個跨頁表格

        判斷條件:
        1. 欄位數量相同
        2. 水平位置對齊 (表格左邊界 x0 相近)
        3. 欄位位置對齊 (如果有欄位位置資訊)

        Args:
            tbl1: 第一頁的表格
            tbl2: 第二頁的表格

        Returns:
            是否為跨頁表格
        """
        # 條件 1: 欄位數量相同
        if tbl1.col_count != tbl2.col_count:
            return False

        # 條件 2: 水平位置對齊 (左邊界)
        x_aligned = abs(tbl1.bbox[0] - tbl2.bbox[0]) <= self.x_tolerance

        if not x_aligned:
            return False

        # 條件 3: 欄位位置對齊 (如果有資訊)
        if tbl1.col_positions and tbl2.col_positions:
            return self._columns_aligned(tbl1.col_positions, tbl2.col_positions)

        # 如果沒有欄位位置資訊, 僅依賴條件 1 和 2
        return True

    def _columns_aligned(
        self,
        cols1: list[float],
        cols2: list[float],
    ) -> bool:
        """檢查兩個表格的欄位是否對齊

        Args:
            cols1: 第一個表格的欄位 x 座標
            cols2: 第二個表格的欄位 x 座標

        Returns:
            欄位是否對齊
        """
        if len(cols1) != len(cols2):
            return False

        for c1, c2 in zip(cols1, cols2, strict=True):
            if abs(c1 - c2) > self.col_width_tolerance:
                return False

        return True

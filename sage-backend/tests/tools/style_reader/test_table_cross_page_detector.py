from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from agents.tools.style_reader.detect_cross_page_tables_tool import (
    ElementType,
    TableInfo,
    _columns_aligned,
    _extract_all_tables,
    _extract_col_positions,
    _find_matching_tables,
    _is_cross_page_table,
    detect_cross_page_tables,
)

# Test constants
CUSTOM_X_TOLERANCE = 15.0
CUSTOM_COL_WIDTH_TOLERANCE = 8.0
DEFAULT_PAGE_HEIGHT = 842.0

# Expected counts
EXPECTED_TABLE_COUNT_TWO = 2
EXPECTED_TABLE_COUNT_THREE = 3
EXPECTED_TABLE_COUNT_FIVE = 5

# Table properties
TABLE_END_PAGE_TWO = 2
TABLE_START_PAGE_ONE = 1


# =============================================================================
# Mock Helpers
# =============================================================================


def create_mock_table(
    bbox: tuple[float, float, float, float],
    col_count: int,
    row_count: int,
    cells: list[tuple[float, float, float, float]] | None = None,
) -> MagicMock:
    """建立 mock 表格物件"""
    mock_table = MagicMock()
    mock_table.bbox = bbox
    mock_table.col_count = col_count
    mock_table.row_count = row_count
    mock_table.cells = cells if cells is not None else []
    return mock_table


def create_mock_page(
    tables: list[MagicMock],
    height: float = DEFAULT_PAGE_HEIGHT,
) -> MagicMock:
    """建立 mock 頁面物件"""
    mock_page = MagicMock()
    mock_page.find_tables.return_value = tables
    mock_page.rect.height = height
    return mock_page


def create_mock_document(pages: list[MagicMock]) -> MagicMock:
    """建立 mock PDF 文件物件"""
    mock_doc = MagicMock()
    mock_doc.__len__ = Mock(return_value=len(pages))
    mock_doc.__getitem__ = Mock(side_effect=lambda i: pages[i])
    mock_doc.__iter__ = Mock(return_value=iter(pages))
    mock_doc.load_page = Mock(side_effect=lambda i: pages[i])
    return mock_doc


def create_table_info(
    page: int,
    bbox: tuple[float, float, float, float],
    col_count: int,
    row_count: int,
    col_positions: list[float] | None = None,
) -> TableInfo:
    """建立 TableInfo 物件的工廠函數"""
    return TableInfo(
        page=page,
        bbox=bbox,
        col_count=col_count,
        row_count=row_count,
        col_positions=col_positions or [],
    )


class TestDetectCrossPageTables:
    """表格跨頁偵測函式測試"""

    def test_detect_file_not_found(self) -> None:
        """測試偵測不存在的檔案"""
        with pytest.raises(FileNotFoundError, match="PDF 檔案不存在"):
            detect_cross_page_tables("/nonexistent/file.pdf")

    def test_detect_with_path_object(self) -> None:
        """測試使用 Path 物件偵測檔案"""
        non_existent_path = Path("/nonexistent/file.pdf")
        with pytest.raises(FileNotFoundError, match="PDF 檔案不存在"):
            detect_cross_page_tables(non_existent_path)

    @patch("agents.tools.style_reader.detect_cross_page_tables_tool.pymupdf.open")
    def test_detect_invalid_pdf(
        self,
        mock_pymupdf_open: Mock,
        tmp_path: Path,
    ) -> None:
        """測試偵測無效的 PDF 檔案"""
        fake_pdf = tmp_path / "invalid.pdf"
        fake_pdf.write_text("not a pdf")

        mock_pymupdf_open.side_effect = Exception("Invalid PDF")

        with pytest.raises(ValueError, match="無法開啟 PDF 檔案"):
            detect_cross_page_tables(fake_pdf)

    @patch("agents.tools.style_reader.detect_cross_page_tables_tool.pymupdf.open")
    def test_detect_empty_pdf(
        self,
        mock_pymupdf_open: Mock,
        tmp_path: Path,
    ) -> None:
        """測試偵測空 PDF (無表格)"""
        test_pdf = tmp_path / "empty.pdf"
        test_pdf.write_text("fake pdf")

        pages = [
            create_mock_page(tables=[]),
            create_mock_page(tables=[]),
        ]
        mock_pymupdf_open.return_value = create_mock_document(pages)

        cross_page_tables, total_tables = detect_cross_page_tables(test_pdf)

        assert total_tables == 0
        assert len(cross_page_tables) == 0

    @patch("agents.tools.style_reader.detect_cross_page_tables_tool.pymupdf.open")
    def test_detect_no_cross_page_tables(
        self,
        mock_pymupdf_open: Mock,
        tmp_path: Path,
    ) -> None:
        """測試偵測無跨頁表格的 PDF"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        # 第一頁有表格在頁面中間
        table1 = create_mock_table(
            bbox=(100, 200, 400, 400),
            col_count=3,
            row_count=5,
            cells=[(100, 200, 200, 250), (200, 200, 300, 250)],
        )
        # 第二頁有表格在頁面中間
        table2 = create_mock_table(
            bbox=(100, 300, 400, 500),
            col_count=3,
            row_count=4,
            cells=[(100, 300, 200, 350), (200, 300, 300, 350)],
        )

        pages = [
            create_mock_page(tables=[table1]),
            create_mock_page(tables=[table2]),
        ]
        mock_pymupdf_open.return_value = create_mock_document(pages)

        cross_page_tables, total_tables = detect_cross_page_tables(test_pdf)

        assert total_tables == EXPECTED_TABLE_COUNT_TWO
        assert len(cross_page_tables) == 0

    @patch("agents.tools.style_reader.detect_cross_page_tables_tool.pymupdf.open")
    def test_detect_cross_page_table_same_columns(
        self,
        mock_pymupdf_open: Mock,
        tmp_path: Path,
    ) -> None:
        """測試偵測相同欄位數的跨頁表格"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        # 第一頁表格在底部 (> 70% 頁高)
        table1 = create_mock_table(
            bbox=(100, 600, 400, DEFAULT_PAGE_HEIGHT),
            col_count=3,
            row_count=5,
            cells=[
                (100, 600, 200, 650),
                (200, 600, 300, 650),
                (300, 600, 400, 650),
            ],
        )
        # 第二頁表格在頂部 (< 30% 頁高), 相同欄位數
        table2 = create_mock_table(
            bbox=(100, 0, 400, 200),
            col_count=3,
            row_count=4,
            cells=[(100, 0, 200, 50), (200, 0, 300, 50), (300, 0, 400, 50)],
        )

        pages = [
            create_mock_page(tables=[table1]),
            create_mock_page(tables=[table2]),
        ]
        mock_pymupdf_open.return_value = create_mock_document(pages)

        cross_page_tables, total_tables = detect_cross_page_tables(test_pdf)

        assert total_tables == EXPECTED_TABLE_COUNT_TWO
        assert len(cross_page_tables) == 1
        assert cross_page_tables[0].element_type == ElementType.TABLE
        assert cross_page_tables[0].start_page == TABLE_START_PAGE_ONE
        assert cross_page_tables[0].end_page == TABLE_END_PAGE_TWO

    @patch("agents.tools.style_reader.detect_cross_page_tables_tool.pymupdf.open")
    def test_detect_no_cross_page_different_columns(
        self,
        mock_pymupdf_open: Mock,
        tmp_path: Path,
    ) -> None:
        """測試不同欄位數的表格不被視為跨頁"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        # 第一頁表格在底部, 3 欄
        table1 = create_mock_table(
            bbox=(100, 600, 400, DEFAULT_PAGE_HEIGHT),
            col_count=3,
            row_count=5,
        )
        # 第二頁表格在頂部, 4 欄 (不同欄位數)
        table2 = create_mock_table(
            bbox=(100, 0, 500, 200),
            col_count=4,
            row_count=4,
        )

        pages = [
            create_mock_page(tables=[table1]),
            create_mock_page(tables=[table2]),
        ]
        mock_pymupdf_open.return_value = create_mock_document(pages)

        cross_page_tables, total_tables = detect_cross_page_tables(test_pdf)

        assert total_tables == EXPECTED_TABLE_COUNT_TWO
        assert len(cross_page_tables) == 0

    @patch("agents.tools.style_reader.detect_cross_page_tables_tool.pymupdf.open")
    def test_detect_no_cross_page_misaligned(
        self,
        mock_pymupdf_open: Mock,
        tmp_path: Path,
    ) -> None:
        """測試 x 位置不對齊的表格不被視為跨頁"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        # 第一頁表格在底部
        table1 = create_mock_table(
            bbox=(100, 600, 400, DEFAULT_PAGE_HEIGHT),
            col_count=3,
            row_count=5,
        )
        # 第二頁表格在頂部, 但 x 位置相差太大
        table2 = create_mock_table(
            bbox=(200, 0, 500, 200),  # x 差 100, 超過容差
            col_count=3,
            row_count=4,
        )

        pages = [
            create_mock_page(tables=[table1]),
            create_mock_page(tables=[table2]),
        ]
        mock_pymupdf_open.return_value = create_mock_document(pages)

        cross_page_tables, total_tables = detect_cross_page_tables(test_pdf)

        assert total_tables == EXPECTED_TABLE_COUNT_TWO
        assert len(cross_page_tables) == 0


class TestIsCrossPageTable:
    """測試 _is_cross_page_table 函式"""

    def test_same_columns(self) -> None:
        """測試相同欄位數的表格判斷"""
        tbl1 = create_table_info(
            page=1, bbox=(100, 600, 400, 842), col_count=3, row_count=5,
        )
        tbl2 = create_table_info(
            page=2, bbox=(100, 0, 400, 200), col_count=3, row_count=4,
        )

        assert _is_cross_page_table(tbl1, tbl2) is True

    def test_different_columns(self) -> None:
        """測試不同欄位數的表格判斷"""
        tbl1 = create_table_info(
            page=1, bbox=(100, 600, 400, 842), col_count=3, row_count=5,
        )
        tbl2 = create_table_info(
            page=2, bbox=(100, 0, 400, 200), col_count=4, row_count=4,
        )

        assert _is_cross_page_table(tbl1, tbl2) is False

    def test_misaligned_x(self) -> None:
        """測試 x 位置不對齊的表格判斷"""
        tbl1 = create_table_info(
            page=1, bbox=(100, 600, 400, 842), col_count=3, row_count=5,
        )
        tbl2 = create_table_info(
            page=2, bbox=(200, 0, 500, 200), col_count=3, row_count=4,
        )

        assert _is_cross_page_table(tbl1, tbl2) is False

    def test_with_col_positions_aligned(self) -> None:
        """測試欄位位置對齊的表格判斷"""
        col_positions = [100.0, 200.0, 300.0, 400.0]
        tbl1 = create_table_info(
            page=1,
            bbox=(100, 600, 400, 842),
            col_count=3,
            row_count=5,
            col_positions=col_positions,
        )
        tbl2 = create_table_info(
            page=2,
            bbox=(100, 0, 400, 200),
            col_count=3,
            row_count=4,
            col_positions=col_positions,  # 完全對齊
        )

        assert _is_cross_page_table(tbl1, tbl2) is True

    def test_with_col_positions_misaligned(self) -> None:
        """測試欄位位置不對齊的表格判斷"""
        tbl1 = create_table_info(
            page=1,
            bbox=(100, 600, 400, 842),
            col_count=3,
            row_count=5,
            col_positions=[100.0, 200.0, 300.0, 400.0],
        )
        tbl2 = create_table_info(
            page=2,
            bbox=(100, 0, 400, 200),
            col_count=3,
            row_count=4,
            col_positions=[100.0, 220.0, 320.0, 400.0],  # 欄位位置不對齊 (差 20 > 5)
        )

        assert _is_cross_page_table(tbl1, tbl2) is False


class TestColumnsAligned:
    """測試 _columns_aligned 函式"""

    def test_same_positions(self) -> None:
        """測試欄位完全對齊"""
        cols1 = [100.0, 200.0, 300.0]
        cols2 = [100.0, 200.0, 300.0]

        result = _columns_aligned(cols1, cols2)

        assert result is True

    def test_within_tolerance(self) -> None:
        """測試欄位在容差內對齊"""
        cols1 = [100.0, 200.0, 300.0]
        cols2 = [103.0, 202.0, 298.0]  # 差距在 5.0 容差內

        result = _columns_aligned(cols1, cols2)

        assert result is True

    def test_exceeds_tolerance(self) -> None:
        """測試欄位超出容差"""
        cols1 = [100.0, 200.0, 300.0]
        cols2 = [100.0, 210.0, 300.0]  # 第二欄差 10 > 5

        result = _columns_aligned(cols1, cols2)

        assert result is False

    def test_different_length(self) -> None:
        """測試不同數量的欄位位置"""
        cols1 = [100.0, 200.0, 300.0]
        cols2 = [100.0, 200.0]

        result = _columns_aligned(cols1, cols2)

        assert result is False


class TestFindMatchingTables:
    """測試 _find_matching_tables 函式"""

    def test_empty(self) -> None:
        """測試空列表的匹配"""
        matches = _find_matching_tables([], [], DEFAULT_PAGE_HEIGHT)
        assert matches == []

    def test_no_bottom_tables(self) -> None:
        """測試當前頁無底部表格"""
        current = [
            create_table_info(
                page=1, bbox=(100, 200, 400, 400), col_count=3, row_count=5,
            ),
        ]
        next_page = [
            create_table_info(page=2, bbox=(100, 0, 400, 200), col_count=3, row_count=4),
        ]

        matches = _find_matching_tables(current, next_page, DEFAULT_PAGE_HEIGHT)

        assert len(matches) == 0

    def test_no_top_tables(self) -> None:
        """測試下一頁無頂部表格"""
        current = [
            create_table_info(
                page=1, bbox=(100, 600, 400, 842), col_count=3, row_count=5,
            ),
        ]
        next_page = [
            create_table_info(
                page=2, bbox=(100, 400, 400, 600), col_count=3, row_count=4,
            ),
        ]

        matches = _find_matching_tables(current, next_page, DEFAULT_PAGE_HEIGHT)

        assert len(matches) == 0

    def test_success(self) -> None:
        """測試成功找到匹配的表格對"""
        current = [
            create_table_info(
                page=1, bbox=(100, 600, 400, 842), col_count=3, row_count=5,
            ),
        ]
        next_page = [
            create_table_info(page=2, bbox=(100, 0, 400, 200), col_count=3, row_count=4),
        ]

        matches = _find_matching_tables(current, next_page, DEFAULT_PAGE_HEIGHT)

        assert len(matches) == 1
        assert matches[0][0].col_count == EXPECTED_TABLE_COUNT_THREE
        assert matches[0][1].col_count == EXPECTED_TABLE_COUNT_THREE


class TestExtractAllTables:
    """測試 _extract_all_tables 函式"""

    def test_empty_doc(self) -> None:
        """測試空文件的表格提取"""
        mock_doc = create_mock_document(pages=[])
        mock_doc.__iter__ = Mock(return_value=iter([]))

        tables = _extract_all_tables(mock_doc)

        assert tables == []

    def test_no_tables(self) -> None:
        """測試無表格頁面的表格提取"""
        page = create_mock_page(tables=[])
        mock_doc = create_mock_document(pages=[page])
        mock_doc.__iter__ = Mock(return_value=iter([page]))

        tables = _extract_all_tables(mock_doc)

        assert tables == []

    def test_success(self) -> None:
        """測試成功提取表格"""
        table1 = create_mock_table(
            bbox=(100, 200, 400, 400),
            col_count=3,
            row_count=5,
            cells=[(100, 200, 200, 250), (200, 200, 300, 250)],
        )
        table2 = create_mock_table(
            bbox=(50, 500, 350, 700),
            col_count=2,
            row_count=4,
            cells=[(50, 500, 200, 550)],
        )

        page = create_mock_page(tables=[table1, table2])
        mock_doc = create_mock_document(pages=[page])
        mock_doc.__iter__ = Mock(return_value=iter([page]))

        tables = _extract_all_tables(mock_doc)

        assert len(tables) == EXPECTED_TABLE_COUNT_TWO
        assert tables[0].page == TABLE_START_PAGE_ONE
        assert tables[0].col_count == EXPECTED_TABLE_COUNT_THREE
        assert tables[0].row_count == EXPECTED_TABLE_COUNT_FIVE
        assert tables[1].col_count == TABLE_END_PAGE_TWO


class TestExtractColPositions:
    """測試 _extract_col_positions 函式"""

    def test_with_cells(self) -> None:
        """測試從 cells 提取欄位位置"""
        mock_table = MagicMock()
        mock_table.cells = [
            (100, 200, 200, 250),  # x0=100, x1=200
            (200, 200, 300, 250),  # x0=200, x1=300
            (300, 200, 400, 250),  # x0=300, x1=400
        ]

        col_positions = _extract_col_positions(mock_table)

        assert col_positions == [100, 200, 300, 400]

    def test_no_cells(self) -> None:
        """測試無 cells 的表格"""
        mock_table = MagicMock()
        mock_table.cells = []

        col_positions = _extract_col_positions(mock_table)

        assert col_positions == []

    def test_none_cells(self) -> None:
        """測試 cells 為 None 的表格"""
        mock_table = MagicMock()
        mock_table.cells = None

        col_positions = _extract_col_positions(mock_table)

        assert col_positions == []

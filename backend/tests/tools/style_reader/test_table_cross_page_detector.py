from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from agents.style_reader.cross_page_models import (
    CrossPageElement,
    ElementType,
    TableInfo,
)
from agents.style_reader.table_cross_page_detector import TableCrossPageDetector

# Test constants
DEFAULT_X_TOLERANCE = 10.0
DEFAULT_COL_WIDTH_TOLERANCE = 5.0
CUSTOM_X_TOLERANCE = 15.0
CUSTOM_COL_WIDTH_TOLERANCE = 8.0
DEFAULT_PAGE_HEIGHT = 842.0


class TestTableCrossPageDetector:
    """表格跨頁偵測器測試"""

    @pytest.fixture
    def detector(self) -> TableCrossPageDetector:
        """建立測試用的表格跨頁偵測器實例"""
        return TableCrossPageDetector(
            x_tolerance=DEFAULT_X_TOLERANCE,
            col_width_tolerance=DEFAULT_COL_WIDTH_TOLERANCE,
        )

    def test_initialization(self, detector: TableCrossPageDetector) -> None:
        """測試偵測器初始化"""
        assert detector.x_tolerance == DEFAULT_X_TOLERANCE
        assert detector.col_width_tolerance == DEFAULT_COL_WIDTH_TOLERANCE

    def test_initialization_custom_values(self) -> None:
        """測試自訂初始化參數"""
        detector = TableCrossPageDetector(
            x_tolerance=CUSTOM_X_TOLERANCE,
            col_width_tolerance=CUSTOM_COL_WIDTH_TOLERANCE,
        )
        assert detector.x_tolerance == CUSTOM_X_TOLERANCE
        assert detector.col_width_tolerance == CUSTOM_COL_WIDTH_TOLERANCE

    def test_detect_file_not_found(self, detector: TableCrossPageDetector) -> None:
        """測試偵測不存在的檔案"""
        with pytest.raises(FileNotFoundError, match="PDF 檔案不存在"):
            detector.detect("/nonexistent/file.pdf")

    def test_detect_with_path_object(self, detector: TableCrossPageDetector) -> None:
        """測試使用 Path 物件偵測檔案"""
        non_existent_path = Path("/nonexistent/file.pdf")
        with pytest.raises(FileNotFoundError, match="PDF 檔案不存在"):
            detector.detect(non_existent_path)

    @patch("agents.style_reader.table_cross_page_detector.pymupdf.open")
    def test_detect_invalid_pdf(
        self,
        mock_pymupdf_open: Mock,
        detector: TableCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測無效的 PDF 檔案"""
        fake_pdf = tmp_path / "invalid.pdf"
        fake_pdf.write_text("not a pdf")

        mock_pymupdf_open.side_effect = Exception("Invalid PDF")

        with pytest.raises(ValueError, match="無法開啟 PDF 檔案"):
            detector.detect(fake_pdf)

    @patch("agents.style_reader.table_cross_page_detector.pymupdf.open")
    def test_detect_empty_pdf(
        self,
        mock_pymupdf_open: Mock,
        detector: TableCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測空 PDF (無表格)"""
        test_pdf = tmp_path / "empty.pdf"
        test_pdf.write_text("fake pdf")

        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        mock_page1 = MagicMock()
        mock_page1.find_tables.return_value = []
        mock_page1.rect.height = DEFAULT_PAGE_HEIGHT

        mock_page2 = MagicMock()
        mock_page2.find_tables.return_value = []
        mock_page2.rect.height = DEFAULT_PAGE_HEIGHT

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_tables, total_tables = detector.detect(test_pdf)

        assert total_tables == 0
        assert len(cross_page_tables) == 0

    @patch("agents.style_reader.table_cross_page_detector.pymupdf.open")
    def test_detect_no_cross_page_tables(
        self,
        mock_pymupdf_open: Mock,
        detector: TableCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測無跨頁表格的 PDF"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        # 第一頁有表格在頁面中間
        mock_table1 = MagicMock()
        mock_table1.bbox = (100, 200, 400, 400)
        mock_table1.col_count = 3
        mock_table1.row_count = 5
        mock_table1.cells = [(100, 200, 200, 250), (200, 200, 300, 250)]

        mock_page1 = MagicMock()
        mock_page1.find_tables.return_value = [mock_table1]
        mock_page1.rect.height = DEFAULT_PAGE_HEIGHT

        # 第二頁有表格在頁面中間
        mock_table2 = MagicMock()
        mock_table2.bbox = (100, 300, 400, 500)
        mock_table2.col_count = 3
        mock_table2.row_count = 4
        mock_table2.cells = [(100, 300, 200, 350), (200, 300, 300, 350)]

        mock_page2 = MagicMock()
        mock_page2.find_tables.return_value = [mock_table2]
        mock_page2.rect.height = DEFAULT_PAGE_HEIGHT

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_tables, total_tables = detector.detect(test_pdf)

        assert total_tables == 2
        assert len(cross_page_tables) == 0

    @patch("agents.style_reader.table_cross_page_detector.pymupdf.open")
    def test_detect_cross_page_table_same_columns(
        self,
        mock_pymupdf_open: Mock,
        detector: TableCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測相同欄位數的跨頁表格"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        # 第一頁表格在底部 (> 70% 頁高)
        mock_table1 = MagicMock()
        mock_table1.bbox = (100, 600, 400, DEFAULT_PAGE_HEIGHT)
        mock_table1.col_count = 3
        mock_table1.row_count = 5
        mock_table1.cells = [
            (100, 600, 200, 650),
            (200, 600, 300, 650),
            (300, 600, 400, 650),
        ]

        mock_page1 = MagicMock()
        mock_page1.find_tables.return_value = [mock_table1]
        mock_page1.rect.height = DEFAULT_PAGE_HEIGHT

        # 第二頁表格在頂部 (< 30% 頁高), 相同欄位數
        mock_table2 = MagicMock()
        mock_table2.bbox = (100, 0, 400, 200)
        mock_table2.col_count = 3
        mock_table2.row_count = 4
        mock_table2.cells = [(100, 0, 200, 50), (200, 0, 300, 50), (300, 0, 400, 50)]

        mock_page2 = MagicMock()
        mock_page2.find_tables.return_value = [mock_table2]
        mock_page2.rect.height = DEFAULT_PAGE_HEIGHT

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_tables, total_tables = detector.detect(test_pdf)

        assert total_tables == 2
        assert len(cross_page_tables) == 1
        assert cross_page_tables[0].element_type == ElementType.TABLE
        assert cross_page_tables[0].start_page == 1
        assert cross_page_tables[0].end_page == 2

    @patch("agents.style_reader.table_cross_page_detector.pymupdf.open")
    def test_detect_no_cross_page_different_columns(
        self,
        mock_pymupdf_open: Mock,
        detector: TableCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試不同欄位數的表格不被視為跨頁"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        # 第一頁表格在底部, 3 欄
        mock_table1 = MagicMock()
        mock_table1.bbox = (100, 600, 400, DEFAULT_PAGE_HEIGHT)
        mock_table1.col_count = 3
        mock_table1.row_count = 5
        mock_table1.cells = []

        mock_page1 = MagicMock()
        mock_page1.find_tables.return_value = [mock_table1]
        mock_page1.rect.height = DEFAULT_PAGE_HEIGHT

        # 第二頁表格在頂部, 4 欄 (不同欄位數)
        mock_table2 = MagicMock()
        mock_table2.bbox = (100, 0, 500, 200)
        mock_table2.col_count = 4
        mock_table2.row_count = 4
        mock_table2.cells = []

        mock_page2 = MagicMock()
        mock_page2.find_tables.return_value = [mock_table2]
        mock_page2.rect.height = DEFAULT_PAGE_HEIGHT

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_tables, total_tables = detector.detect(test_pdf)

        assert total_tables == 2
        assert len(cross_page_tables) == 0

    @patch("agents.style_reader.table_cross_page_detector.pymupdf.open")
    def test_detect_no_cross_page_misaligned(
        self,
        mock_pymupdf_open: Mock,
        detector: TableCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試 x 位置不對齊的表格不被視為跨頁"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        # 第一頁表格在底部
        mock_table1 = MagicMock()
        mock_table1.bbox = (100, 600, 400, DEFAULT_PAGE_HEIGHT)
        mock_table1.col_count = 3
        mock_table1.row_count = 5
        mock_table1.cells = []

        mock_page1 = MagicMock()
        mock_page1.find_tables.return_value = [mock_table1]
        mock_page1.rect.height = DEFAULT_PAGE_HEIGHT

        # 第二頁表格在頂部, 但 x 位置相差太大
        mock_table2 = MagicMock()
        mock_table2.bbox = (200, 0, 500, 200)  # x 差 100, 超過容差
        mock_table2.col_count = 3
        mock_table2.row_count = 4
        mock_table2.cells = []

        mock_page2 = MagicMock()
        mock_page2.find_tables.return_value = [mock_table2]
        mock_page2.rect.height = DEFAULT_PAGE_HEIGHT

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_tables, total_tables = detector.detect(test_pdf)

        assert total_tables == 2
        assert len(cross_page_tables) == 0

    def test_is_cross_page_table_same_columns(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試相同欄位數的表格判斷"""
        tbl1 = TableInfo(
            page=1,
            bbox=(100, 600, 400, 842),
            col_count=3,
            row_count=5,
            col_positions=[],
        )
        tbl2 = TableInfo(
            page=2, bbox=(100, 0, 400, 200), col_count=3, row_count=4, col_positions=[]
        )

        result = detector._is_cross_page_table(tbl1, tbl2)  # noqa: SLF001

        assert result is True

    def test_is_cross_page_table_different_columns(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試不同欄位數的表格判斷"""
        tbl1 = TableInfo(
            page=1,
            bbox=(100, 600, 400, 842),
            col_count=3,
            row_count=5,
            col_positions=[],
        )
        tbl2 = TableInfo(
            page=2, bbox=(100, 0, 400, 200), col_count=4, row_count=4, col_positions=[]
        )

        result = detector._is_cross_page_table(tbl1, tbl2)  # noqa: SLF001

        assert result is False

    def test_is_cross_page_table_misaligned_x(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試 x 位置不對齊的表格判斷"""
        tbl1 = TableInfo(
            page=1,
            bbox=(100, 600, 400, 842),
            col_count=3,
            row_count=5,
            col_positions=[],
        )
        tbl2 = TableInfo(
            page=2, bbox=(200, 0, 500, 200), col_count=3, row_count=4, col_positions=[]
        )

        result = detector._is_cross_page_table(tbl1, tbl2)  # noqa: SLF001

        assert result is False

    def test_is_cross_page_table_with_col_positions_aligned(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試欄位位置對齊的表格判斷"""
        tbl1 = TableInfo(
            page=1,
            bbox=(100, 600, 400, 842),
            col_count=3,
            row_count=5,
            col_positions=[100, 200, 300, 400],
        )
        tbl2 = TableInfo(
            page=2,
            bbox=(100, 0, 400, 200),
            col_count=3,
            row_count=4,
            col_positions=[100, 200, 300, 400],  # 完全對齊
        )

        result = detector._is_cross_page_table(tbl1, tbl2)  # noqa: SLF001

        assert result is True

    def test_is_cross_page_table_with_col_positions_misaligned(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試欄位位置不對齊的表格判斷"""
        tbl1 = TableInfo(
            page=1,
            bbox=(100, 600, 400, 842),
            col_count=3,
            row_count=5,
            col_positions=[100, 200, 300, 400],
        )
        tbl2 = TableInfo(
            page=2,
            bbox=(100, 0, 400, 200),
            col_count=3,
            row_count=4,
            col_positions=[100, 220, 320, 400],  # 欄位位置不對齊 (差 20 > 5)
        )

        result = detector._is_cross_page_table(tbl1, tbl2)  # noqa: SLF001

        assert result is False

    def test_columns_aligned_same_positions(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試欄位完全對齊"""
        cols1 = [100.0, 200.0, 300.0]
        cols2 = [100.0, 200.0, 300.0]

        result = detector._columns_aligned(cols1, cols2)  # noqa: SLF001

        assert result is True

    def test_columns_aligned_within_tolerance(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試欄位在容差內對齊"""
        cols1 = [100.0, 200.0, 300.0]
        cols2 = [103.0, 202.0, 298.0]  # 差距在 5.0 容差內

        result = detector._columns_aligned(cols1, cols2)  # noqa: SLF001

        assert result is True

    def test_columns_aligned_exceeds_tolerance(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試欄位超出容差"""
        cols1 = [100.0, 200.0, 300.0]
        cols2 = [100.0, 210.0, 300.0]  # 第二欄差 10 > 5

        result = detector._columns_aligned(cols1, cols2)  # noqa: SLF001

        assert result is False

    def test_columns_aligned_different_length(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試不同數量的欄位位置"""
        cols1 = [100.0, 200.0, 300.0]
        cols2 = [100.0, 200.0]

        result = detector._columns_aligned(cols1, cols2)  # noqa: SLF001

        assert result is False

    def test_find_matching_tables_empty(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試空列表的匹配"""
        matches = detector._find_matching_tables([], [], DEFAULT_PAGE_HEIGHT)  # noqa: SLF001
        assert matches == []

    def test_find_matching_tables_no_bottom_tables(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試當前頁無底部表格"""
        current = [
            TableInfo(page=1, bbox=(100, 200, 400, 400), col_count=3, row_count=5)
        ]
        next_page = [
            TableInfo(page=2, bbox=(100, 0, 400, 200), col_count=3, row_count=4)
        ]

        matches = detector._find_matching_tables(
            current, next_page, DEFAULT_PAGE_HEIGHT
        )  # noqa: SLF001

        assert len(matches) == 0

    def test_find_matching_tables_no_top_tables(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試下一頁無頂部表格"""
        current = [
            TableInfo(page=1, bbox=(100, 600, 400, 842), col_count=3, row_count=5)
        ]
        next_page = [
            TableInfo(page=2, bbox=(100, 400, 400, 600), col_count=3, row_count=4)
        ]

        matches = detector._find_matching_tables(
            current, next_page, DEFAULT_PAGE_HEIGHT
        )  # noqa: SLF001

        assert len(matches) == 0

    def test_find_matching_tables_success(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試成功找到匹配的表格對"""
        current = [
            TableInfo(page=1, bbox=(100, 600, 400, 842), col_count=3, row_count=5)
        ]
        next_page = [
            TableInfo(page=2, bbox=(100, 0, 400, 200), col_count=3, row_count=4)
        ]

        matches = detector._find_matching_tables(
            current, next_page, DEFAULT_PAGE_HEIGHT
        )  # noqa: SLF001

        assert len(matches) == 1
        assert matches[0][0].col_count == 3
        assert matches[0][1].col_count == 3

    def test_extract_all_tables_empty_doc(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試空文件的表格提取"""
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=0)

        tables = detector._extract_all_tables(mock_doc)  # noqa: SLF001

        assert tables == []

    def test_extract_all_tables_no_tables(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試無表格頁面的表格提取"""
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=1)

        mock_page = MagicMock()
        mock_page.find_tables.return_value = []

        mock_doc.__getitem__ = Mock(return_value=mock_page)

        tables = detector._extract_all_tables(mock_doc)  # noqa: SLF001

        assert tables == []

    def test_extract_all_tables_success(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試成功提取表格"""
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=1)

        mock_table1 = MagicMock()
        mock_table1.bbox = (100, 200, 400, 400)
        mock_table1.col_count = 3
        mock_table1.row_count = 5
        mock_table1.cells = [(100, 200, 200, 250), (200, 200, 300, 250)]

        mock_table2 = MagicMock()
        mock_table2.bbox = (50, 500, 350, 700)
        mock_table2.col_count = 2
        mock_table2.row_count = 4
        mock_table2.cells = [(50, 500, 200, 550)]

        mock_page = MagicMock()
        mock_page.find_tables.return_value = [mock_table1, mock_table2]

        mock_doc.__getitem__ = Mock(return_value=mock_page)

        tables = detector._extract_all_tables(mock_doc)  # noqa: SLF001

        assert len(tables) == 2
        assert tables[0].page == 1
        assert tables[0].col_count == 3
        assert tables[0].row_count == 5
        assert tables[1].col_count == 2

    def test_extract_col_positions_with_cells(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試從 cells 提取欄位位置"""
        mock_table = MagicMock()
        mock_table.cells = [
            (100, 200, 200, 250),  # x0=100, x1=200
            (200, 200, 300, 250),  # x0=200, x1=300
            (300, 200, 400, 250),  # x0=300, x1=400
        ]

        col_positions = detector._extract_col_positions(mock_table)  # noqa: SLF001

        assert col_positions == [100, 200, 300, 400]

    def test_extract_col_positions_no_cells(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試無 cells 的表格"""
        mock_table = MagicMock()
        mock_table.cells = []

        col_positions = detector._extract_col_positions(mock_table)  # noqa: SLF001

        assert col_positions == []

    def test_extract_col_positions_none_cells(
        self,
        detector: TableCrossPageDetector,
    ) -> None:
        """測試 cells 為 None 的表格"""
        mock_table = MagicMock()
        mock_table.cells = None

        col_positions = detector._extract_col_positions(mock_table)  # noqa: SLF001

        assert col_positions == []

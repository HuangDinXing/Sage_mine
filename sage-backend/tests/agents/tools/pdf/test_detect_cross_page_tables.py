from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from agents.tools.pdf.detect_cross_page_tables import (
    TableInfo,
    _columns_aligned,
    _detect_cross_page_tables_impl,
    _extract_col_positions,
    _find_matching_tables,
    _is_cross_page_table,
)

# =============================================================================
# Fixtures
# =============================================================================

_PAGE_HEIGHT = 842.0


def _table_info(
    page: int,
    bbox: tuple[float, float, float, float],
    col_count: int,
    row_count: int = 5,
    col_positions: list[float] | None = None,
) -> TableInfo:
    return TableInfo(
        page=page,
        bbox=bbox,
        col_count=col_count,
        row_count=row_count,
        col_positions=col_positions or [],
    )


def _mock_table(
    bbox: tuple[float, float, float, float],
    col_count: int,
    row_count: int = 5,
    cells: list[tuple[float, float, float, float]] | None = None,
) -> MagicMock:
    table = MagicMock()
    table.bbox = bbox
    table.col_count = col_count
    table.row_count = row_count
    table.cells = cells if cells is not None else []
    return table


def _mock_page(tables: list[MagicMock], height: float = _PAGE_HEIGHT) -> MagicMock:
    page = MagicMock()
    page.find_tables.return_value = tables
    page.rect.height = height
    return page


def _mock_doc(pages: list[MagicMock]) -> MagicMock:
    doc = MagicMock()
    doc.__len__ = Mock(return_value=len(pages))
    doc.load_page = Mock(side_effect=lambda i: pages[i])
    return doc


def _make_pdf(tmp_path: Path) -> Path:
    pdf = tmp_path / "test.pdf"
    pdf.write_text("fake pdf")
    return pdf


# =============================================================================
# Tests
# =============================================================================


class TestColumnsAligned:
    def test_identical_positions(self) -> None:
        assert _columns_aligned([100.0, 200.0, 300.0], [100.0, 200.0, 300.0]) is True

    def test_within_default_tolerance(self) -> None:
        # default tolerance is 5.0; offsets ≤ 5 should still align
        assert _columns_aligned([100.0, 200.0, 300.0], [103.0, 202.0, 298.0]) is True

    def test_exceeds_tolerance(self) -> None:
        assert _columns_aligned([100.0, 200.0, 300.0], [100.0, 210.0, 300.0]) is False

    def test_different_lengths(self) -> None:
        assert _columns_aligned([100.0, 200.0, 300.0], [100.0, 200.0]) is False

    def test_custom_tolerance_overrides_default(self) -> None:
        # diff of 8 fails default 5.0, passes tolerance 10.0
        assert _columns_aligned([100.0], [108.0]) is False
        assert _columns_aligned([100.0], [108.0], col_width_tolerance=10.0) is True


class TestIsCrossPageTable:
    def test_same_columns_aligned_x_returns_true(self) -> None:
        tbl1 = _table_info(page=1, bbox=(100, 600, 400, 842), col_count=3)
        tbl2 = _table_info(page=2, bbox=(100, 0, 400, 200), col_count=3)

        assert _is_cross_page_table(tbl1, tbl2) is True

    def test_different_column_counts_returns_false(self) -> None:
        tbl1 = _table_info(page=1, bbox=(100, 600, 400, 842), col_count=3)
        tbl2 = _table_info(page=2, bbox=(100, 0, 500, 200), col_count=4)

        assert _is_cross_page_table(tbl1, tbl2) is False

    def test_x_misalignment_returns_false(self) -> None:
        tbl1 = _table_info(page=1, bbox=(100, 600, 400, 842), col_count=3)
        tbl2 = _table_info(page=2, bbox=(200, 0, 500, 200), col_count=3)

        assert _is_cross_page_table(tbl1, tbl2) is False

    def test_col_positions_aligned_returns_true(self) -> None:
        positions = [100.0, 200.0, 300.0, 400.0]
        tbl1 = _table_info(
            page=1, bbox=(100, 600, 400, 842), col_count=3, col_positions=positions
        )
        tbl2 = _table_info(
            page=2, bbox=(100, 0, 400, 200), col_count=3, col_positions=positions
        )

        assert _is_cross_page_table(tbl1, tbl2) is True

    def test_col_positions_misaligned_returns_false(self) -> None:
        tbl1 = _table_info(
            page=1,
            bbox=(100, 600, 400, 842),
            col_count=3,
            col_positions=[100.0, 200.0, 300.0, 400.0],
        )
        tbl2 = _table_info(
            page=2,
            bbox=(100, 0, 400, 200),
            col_count=3,
            col_positions=[100.0, 220.0, 320.0, 400.0],
        )

        assert _is_cross_page_table(tbl1, tbl2) is False


class TestFindMatchingTables:
    def test_empty_lists(self) -> None:
        assert _find_matching_tables([], [], _PAGE_HEIGHT) == []

    def test_current_table_above_bottom_band_skipped(self) -> None:
        # bbox y1 = 400 < 0.7 * 842 = 589.4 → not in bottom 30%
        current = [_table_info(page=1, bbox=(100, 200, 400, 400), col_count=3)]
        next_page = [_table_info(page=2, bbox=(100, 0, 400, 200), col_count=3)]

        assert _find_matching_tables(current, next_page, _PAGE_HEIGHT) == []

    def test_next_table_below_top_band_skipped(self) -> None:
        # bbox y0 = 400 > 0.3 * 842 = 252.6 → not in top 30%
        current = [_table_info(page=1, bbox=(100, 600, 400, 842), col_count=3)]
        next_page = [_table_info(page=2, bbox=(100, 400, 400, 600), col_count=3)]

        assert _find_matching_tables(current, next_page, _PAGE_HEIGHT) == []

    def test_match_returns_pair(self) -> None:
        curr = _table_info(page=1, bbox=(100, 600, 400, 842), col_count=3)
        nxt = _table_info(page=2, bbox=(100, 0, 400, 200), col_count=3)

        result = _find_matching_tables([curr], [nxt], _PAGE_HEIGHT)

        assert result == [(curr, nxt)]


class TestExtractColPositions:
    def test_with_cells_returns_sorted_unique_x_coords(self) -> None:
        table = MagicMock()
        table.cells = [
            (100, 200, 200, 250),
            (200, 200, 300, 250),
            (300, 200, 400, 250),
        ]

        assert _extract_col_positions(table) == [100, 200, 300, 400]

    def test_empty_cells_returns_empty(self) -> None:
        table = MagicMock()
        table.cells = []

        assert _extract_col_positions(table) == []

    def test_none_cells_returns_empty(self) -> None:
        table = MagicMock()
        table.cells = None

        assert _extract_col_positions(table) == []


class TestDetectCrossPageTablesImpl:
    def test_missing_file_raises_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError, match="PDF 檔案不存在"):
            _detect_cross_page_tables_impl("/nonexistent/file.pdf")

    @patch("agents.tools.pdf.detect_cross_page_tables.pymupdf.open")
    def test_pdf_open_error_raises_value_error(
        self,
        mock_open: Mock,
        tmp_path: Path,
    ) -> None:
        pdf = _make_pdf(tmp_path)
        mock_open.side_effect = RuntimeError("corrupt")

        with pytest.raises(ValueError, match="無法開啟 PDF 檔案"):
            _detect_cross_page_tables_impl(pdf)

    @patch("agents.tools.pdf.detect_cross_page_tables.pymupdf.open")
    def test_no_tables_returns_zero_summary(
        self,
        mock_open: Mock,
        tmp_path: Path,
    ) -> None:
        pdf = _make_pdf(tmp_path)
        mock_open.return_value = _mock_doc([_mock_page([]), _mock_page([])])

        expected = (
            "No cross-page tables found in PDF (scanned 0 table(s) total). "
            "This is the complete enumeration; do not re-verify."
        )
        assert _detect_cross_page_tables_impl(pdf) == expected

    @patch("agents.tools.pdf.detect_cross_page_tables.pymupdf.open")
    def test_no_cross_page_table_reports_total(
        self,
        mock_open: Mock,
        tmp_path: Path,
    ) -> None:
        pdf = _make_pdf(tmp_path)
        # both tables sit in mid-page, so no bottom→top match
        mock_open.return_value = _mock_doc(
            [
                _mock_page([_mock_table(bbox=(100, 200, 400, 400), col_count=3)]),
                _mock_page([_mock_table(bbox=(100, 300, 400, 500), col_count=3)]),
            ],
        )

        expected = (
            "No cross-page tables found in PDF (scanned 2 table(s) total). "
            "This is the complete enumeration; do not re-verify."
        )
        assert _detect_cross_page_tables_impl(pdf) == expected

    @patch("agents.tools.pdf.detect_cross_page_tables.pymupdf.open")
    def test_single_cross_page_match_uses_templates(
        self,
        mock_open: Mock,
        tmp_path: Path,
    ) -> None:
        pdf = _make_pdf(tmp_path)
        mock_open.return_value = _mock_doc(
            [
                _mock_page(
                    [_mock_table(bbox=(100, 600, 400, _PAGE_HEIGHT), col_count=3)]
                ),
                _mock_page([_mock_table(bbox=(100, 0, 400, 200), col_count=3)]),
            ],
        )

        expected = (
            "p1-2: 跨頁表格 (第 1-2 頁, 3 欄)\n(1 cross-page tables out of 2 total)"
        )
        assert _detect_cross_page_tables_impl(pdf) == expected

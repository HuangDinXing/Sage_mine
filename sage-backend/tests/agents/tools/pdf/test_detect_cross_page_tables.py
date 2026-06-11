from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pymupdf
import pytest

from agents.tools.pdf.detect_cross_page_tables import (
    _EDGE_MARGIN_RATIO,
    TableInfo,
    _columns_aligned,
    _detect_cross_page_tables_impl,
    _extract_col_positions,
    _find_matching_tables,
    _is_cross_page_table,
    _is_folio_text,
    _learn_body_margins,
    _page_body_bounds_ratio,
)

# =============================================================================
# Fixtures
# =============================================================================

_PAGE_HEIGHT = 842.0
_MIN_OVERFLOW_PAGES = 2

# PyMuPDF's get_text("blocks") tuple: (x0, y0, x1, y1, text, no, type)
_TextBlock = tuple[float, float, float, float, str, int, int]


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


def _text_block(
    y0: float,
    y1: float,
    text: str = "body",
    x0: float = 100.0,
    x1: float = 400.0,
) -> _TextBlock:
    return (x0, y0, x1, y1, text, 0, 0)


def _mock_page(
    tables: list[MagicMock],
    height: float = _PAGE_HEIGHT,
    blocks: list[_TextBlock] | None = None,
) -> MagicMock:
    page = MagicMock()
    page.find_tables.return_value = tables
    page.rect.height = height
    page.get_text.return_value = blocks if blocks is not None else []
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


def _make_long_table_pdf(tmp_path: Path, n_rows: int = 60) -> Path:
    """Render one long bordered table that PyMuPDF's Story engine flows across
    pages by itself. The page-break positions are decided by the layout engine,
    not by the test, so detecting the resulting boundaries is a non-circular check.
    """
    rows = "".join(
        f"<tr><td>{i}</td><td>Feature-{i} value</td><td>Degree/s</td></tr>"
        for i in range(1, n_rows + 1)
    )
    html = (
        "<h2>Extracted features</h2>"
        "<p>The following long table lists every feature.</p>"
        "<table><thead><tr><th>No</th><th>Name</th><th>Unit</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
        "<p>Trailing paragraph after the table.</p>"
    )
    css = (
        "table { border-collapse: collapse; width: 100%; }"
        "td, th { border: 1px solid black; padding: 4px; font-size: 11px; }"
    )

    pdf = tmp_path / "long_table.pdf"
    story = pymupdf.Story(html=html, user_css=css)
    writer = pymupdf.DocumentWriter(str(pdf))
    media = pymupdf.paper_rect("a4")
    margin = 72  # the body region these margins carve out is what overflows
    where = pymupdf.Rect(
        margin, margin, media.width - margin, media.height - margin
    )
    more = 1
    while more:
        device = writer.begin_page(media)
        more, _ = story.place(where)
        story.draw(device)
        writer.end_page()
    writer.close()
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
        # bbox y1 = 400 does not reach the bottom edge (0.85 * 842 = 715.7)
        current = [_table_info(page=1, bbox=(100, 200, 400, 400), col_count=3)]
        next_page = [_table_info(page=2, bbox=(100, 0, 400, 200), col_count=3)]

        assert _find_matching_tables(current, next_page, _PAGE_HEIGHT) == []

    def test_next_table_below_top_band_skipped(self) -> None:
        # bbox y0 = 400 does not start at the top edge (0.15 * 842 = 126.3)
        current = [_table_info(page=1, bbox=(100, 600, 400, 842), col_count=3)]
        next_page = [_table_info(page=2, bbox=(100, 400, 400, 600), col_count=3)]

        assert _find_matching_tables(current, next_page, _PAGE_HEIGHT) == []

    def test_table_ending_low_with_blank_space_below_not_matched(self) -> None:
        # Regression: a table that ends low on the page (y1 = 590) but still has
        # ~30% of blank page below it did NOT overflow, so it must not be paired
        # with a structurally similar but unrelated table near the next page top.
        current = [_table_info(page=1, bbox=(100, 350, 400, 590), col_count=3)]
        next_page = [_table_info(page=2, bbox=(100, 80, 400, 320), col_count=3)]

        assert _find_matching_tables(current, next_page, _PAGE_HEIGHT) == []

    def test_match_returns_pair(self) -> None:
        curr = _table_info(page=1, bbox=(100, 600, 400, 842), col_count=3)
        nxt = _table_info(page=2, bbox=(100, 0, 400, 200), col_count=3)

        result = _find_matching_tables([curr], [nxt], _PAGE_HEIGHT)

        assert result == [(curr, nxt)]

    def test_learned_margins_overflow_matches(self) -> None:
        # Learned body region: top 10%, bottom 90% of a 1000pt page.
        curr = _table_info(page=1, bbox=(100, 700, 400, 910), col_count=3)
        nxt = _table_info(page=2, bbox=(100, 105, 400, 300), col_count=3)

        result = _find_matching_tables(
            [curr], [nxt], 1000.0, top_margin_ratio=0.1, bottom_margin_ratio=0.9
        )

        assert result == [(curr, nxt)]

    def test_new_captioned_table_at_top_rejected(self) -> None:
        # The next page starts with a *new* table whose caption sits at the top
        # edge, pushing the grid below the learned top margin -> not a match.
        curr = _table_info(page=1, bbox=(100, 700, 400, 910), col_count=3)
        nxt = _table_info(page=2, bbox=(100, 170, 400, 360), col_count=3)

        result = _find_matching_tables(
            [curr], [nxt], 1000.0, top_margin_ratio=0.1, bottom_margin_ratio=0.9
        )

        assert result == []

    def test_table_not_reaching_learned_bottom_rejected(self) -> None:
        # Table ends at y=820 on a page whose body reaches 900 -> did not overflow.
        curr = _table_info(page=1, bbox=(100, 500, 400, 820), col_count=3)
        nxt = _table_info(page=2, bbox=(100, 105, 400, 300), col_count=3)

        result = _find_matching_tables(
            [curr], [nxt], 1000.0, top_margin_ratio=0.1, bottom_margin_ratio=0.9
        )

        assert result == []


class TestIsFolioText:
    @pytest.mark.parametrize("text", ["24", "  7 ", "iv", "XII", "- 12 -", "(3)"])
    def test_folio_like_text(self, text: str) -> None:
        assert _is_folio_text(text) is True

    @pytest.mark.parametrize(
        "text", ["Table 4.3", "特徵編號", "", "   ", "（續）", "1234567890123"]
    )
    def test_non_folio_text(self, text: str) -> None:
        assert _is_folio_text(text) is False


class TestPageBodyBoundsRatio:
    def test_excludes_header_footer_and_folio(self) -> None:
        page = _mock_page(
            tables=[],
            height=1000.0,
            blocks=[
                _text_block(10, 30, "Running header"),  # in top band -> excluded
                _text_block(100, 140, "first paragraph"),
                _text_block(800, 900, "last paragraph"),
                _text_block(950, 970, "24"),  # folio -> excluded
            ],
        )

        assert _page_body_bounds_ratio(page) == (0.1, 0.9)

    def test_no_body_text_returns_none(self) -> None:
        page = _mock_page(tables=[], height=1000.0, blocks=[])

        assert _page_body_bounds_ratio(page) is None

    def test_only_folio_returns_none(self) -> None:
        page = _mock_page(
            tables=[], height=1000.0, blocks=[_text_block(950, 970, "24")]
        )

        assert _page_body_bounds_ratio(page) is None


class TestLearnBodyMargins:
    def test_learns_min_top_and_max_bottom_across_pages(self) -> None:
        doc = _mock_doc(
            [
                _mock_page(
                    tables=[],
                    height=1000.0,
                    blocks=[_text_block(120, 160), _text_block(800, 850)],
                ),
                _mock_page(
                    tables=[],
                    height=1000.0,
                    blocks=[_text_block(100, 140), _text_block(860, 900)],
                ),
            ]
        )

        assert _learn_body_margins(doc) == (0.1, 0.9)

    def test_no_text_falls_back_to_edge_margin(self) -> None:
        doc = _mock_doc([_mock_page(tables=[]), _mock_page(tables=[])])

        assert _learn_body_margins(doc) == (
            _EDGE_MARGIN_RATIO,
            1.0 - _EDGE_MARGIN_RATIO,
        )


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


class TestLongTableIntegration:
    """End-to-end check on a real generated PDF (PyMuPDF is NOT mocked)."""

    def test_long_table_flowing_across_pages_is_detected(
        self,
        tmp_path: Path,
    ) -> None:
        pdf = _make_long_table_pdf(tmp_path)

        doc = pymupdf.open(pdf)
        n_pages = len(doc)
        doc.close()
        assert n_pages >= _MIN_OVERFLOW_PAGES, "fixture must overflow across pages"

        result = _detect_cross_page_tables_impl(pdf)

        assert "No cross-page tables found" not in result
        assert "p1-2:" in result
        # One table flowing through every page => one boundary per page gap.
        assert result.count("跨頁表格") == n_pages - 1

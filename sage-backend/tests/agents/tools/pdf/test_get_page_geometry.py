from pathlib import Path

import pymupdf
import pytest

from agents.tools.pdf.get_page_geometry import (
    _compress_page_ranges,
    _get_page_geometry_impl,
    _median,
)

_WIDTH = 595
_HEIGHT = 842
_BODY_X = 72
_SHIFTED_X = 300
_DEVIATING_PAGE_SMALL = 3
_DEVIATING_PAGE_WIDE = 10
_ODD_MEDIAN = 2.0
_EVEN_MEDIAN = 2.5


def _add_page(doc: pymupdf.Document, *, text_x: float = _BODY_X) -> None:
    page = doc.new_page(width=_WIDTH, height=_HEIGHT)
    page.insert_text((text_x, 100), "Top line of the page body")
    page.insert_text((text_x, 700), "Bottom line of the page body")


@pytest.fixture
def uniform_pdf(tmp_path: Path) -> Path:
    """5 pages, all with identical text placement."""
    path = tmp_path / "uniform.pdf"
    with pymupdf.open() as doc:
        for _ in range(5):
            _add_page(doc)
        doc.save(path)
    return path


@pytest.fixture
def deviating_pdf(tmp_path: Path) -> Path:
    """5 pages; page 3's text is shifted right by a lot."""
    path = tmp_path / "deviating.pdf"
    with pymupdf.open() as doc:
        for page_number in range(1, 6):
            _add_page(
                doc,
                text_x=_SHIFTED_X
                if page_number == _DEVIATING_PAGE_SMALL
                else _BODY_X,
            )
        doc.save(path)
    return path


@pytest.fixture
def wide_pdf(tmp_path: Path) -> Path:
    """25 pages (compact-report territory); page 10 deviates."""
    path = tmp_path / "wide.pdf"
    with pymupdf.open() as doc:
        for page_number in range(1, 26):
            _add_page(
                doc,
                text_x=_SHIFTED_X
                if page_number == _DEVIATING_PAGE_WIDE
                else _BODY_X,
            )
        doc.save(path)
    return path


class TestPureHelpers:
    def test_compress_page_ranges(self) -> None:
        assert _compress_page_ranges([1, 2, 3, 5, 9, 10]) == "p1-3, p5, p9-10"

    def test_median_odd_and_even(self) -> None:
        assert _median([3.0, 1.0, 2.0]) == _ODD_MEDIAN
        assert _median([1.0, 2.0, 3.0, 4.0]) == _EVEN_MEDIAN


class TestDetailReport:
    def test_lists_every_page_with_margins_and_median(
        self,
        uniform_pdf: Path,
    ) -> None:
        result = _get_page_geometry_impl(uniform_pdf, 1, None)

        for page_number in range(1, 6):
            assert f"p{page_number}: 595x842pt" in result
        assert "Median margins:" in result

    def test_uniform_pages_report_no_deviation(self, uniform_pdf: Path) -> None:
        result = _get_page_geometry_impl(uniform_pdf, 1, None)

        assert "from median: none" in result

    def test_shifted_page_is_flagged_with_the_deviating_side(
        self,
        deviating_pdf: Path,
    ) -> None:
        result = _get_page_geometry_impl(deviating_pdf, 1, None)

        # Page 3's left margin moved from 72 to 300pt: flag L (and R, since
        # the text block's right edge moved too).
        assert "p3 (L" in result

    def test_invalid_range_returns_error(self, uniform_pdf: Path) -> None:
        result = _get_page_geometry_impl(uniform_pdf, 4, 99)

        assert result.startswith("Error:")

    def test_single_page_range_skips_median(self, uniform_pdf: Path) -> None:
        result = _get_page_geometry_impl(uniform_pdf, 1, 1)

        assert "p1: 595x842pt" in result
        assert "Median margins:" not in result


class TestCompactReport:
    def test_conforming_pages_collapse_into_one_line(self, wide_pdf: Path) -> None:
        result = _get_page_geometry_impl(wide_pdf, 1, None)

        assert "p1-9, p11-25" in result
        assert "all margins within" in result
        assert "(24 page(s))" in result

    def test_deviating_page_is_listed_individually_with_reasons(
        self,
        wide_pdf: Path,
    ) -> None:
        result = _get_page_geometry_impl(wide_pdf, 1, None)

        assert "p10: 595x842pt" in result
        assert "Median margins:" in result

    def test_compact_report_omits_per_page_lines_for_conforming_pages(
        self,
        wide_pdf: Path,
    ) -> None:
        result = _get_page_geometry_impl(wide_pdf, 1, None)

        assert "p5: 595x842pt" not in result

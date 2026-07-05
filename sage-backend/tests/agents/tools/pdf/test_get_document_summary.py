from pathlib import Path

import pymupdf
import pytest

from agents.tools.pdf._pdf import compress_page_ranges
from agents.tools.pdf.get_document_summary import _get_document_summary_impl


@pytest.fixture
def pdf_path(tmp_path: Path) -> Path:
    path = tmp_path / "thesis.pdf"
    with pymupdf.open() as doc:
        page1 = doc.new_page(width=595, height=842)
        page1.insert_text((72, 100), "First page text")
        doc.new_page(width=595, height=842)  # no text
        page3 = doc.new_page(width=595, height=842)
        page3.insert_text((72, 100), "Third page text")
        doc.save(path)
    return path


class TestCompressPageRanges:
    def test_consecutive_pages_become_a_range(self) -> None:
        assert compress_page_ranges([1, 2, 3, 4, 5]) == "p1-5"

    def test_gaps_split_segments(self) -> None:
        assert compress_page_ranges([1, 2, 3, 5, 9, 10]) == "p1-3, p5, p9-10"

    def test_segments_beyond_max_are_truncated(self) -> None:
        result = compress_page_ranges([1, 3, 5, 7], max_segments=3)

        assert result == "p1, p3, p5, +1 more segment(s)"


class TestGetDocumentSummaryImpl:
    def test_reports_page_count_and_sizes(self, pdf_path: Path) -> None:
        result = _get_document_summary_impl(pdf_path)

        assert "Pages: 3" in result
        assert "595x842pt x3" in result

    def test_lists_fonts_with_their_pages(self, pdf_path: Path) -> None:
        result = _get_document_summary_impl(pdf_path)

        assert "Fonts (basefont: pages):" in result
        # Text sits on pages 1 and 3 only; the font's page list must show that.
        assert "p1, p3" in result

    def test_textless_document_reports_no_fonts(self, tmp_path: Path) -> None:
        path = tmp_path / "blank.pdf"
        with pymupdf.open() as doc:
            doc.new_page(width=595, height=842)
            doc.save(path)

        result = _get_document_summary_impl(path)

        assert "Fonts: none referenced" in result

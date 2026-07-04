from pathlib import Path

import pymupdf
import pytest

from agents.tools.pdf.read_page_layout import _read_page_layout_impl


@pytest.fixture
def pdf_path(tmp_path: Path) -> Path:
    path = tmp_path / "thesis.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 100), "Chapter 1 Introduction", fontsize=16)
        page.insert_text((72, 300), "Body paragraph text", fontsize=12)
        doc.new_page(width=595, height=842)  # image-only / empty page
        doc.save(path)
    return path


class TestReadPageLayoutImpl:
    def test_reports_blocks_with_indices_and_bboxes(self, pdf_path: Path) -> None:
        result = _read_page_layout_impl(pdf_path, 1)

        assert result.startswith("Page 1 (595x842pt):")
        assert "b0 bbox=(" in result
        assert "b1 bbox=(" in result

    def test_reports_fonts_and_text_preview(self, pdf_path: Path) -> None:
        result = _read_page_layout_impl(pdf_path, 1)

        assert "fonts=[" in result
        assert "Chapter 1 Introduction" in result

    def test_empty_page_points_to_screenshot(self, pdf_path: Path) -> None:
        result = _read_page_layout_impl(pdf_path, 2)

        assert "no extractable text" in result
        assert "screenshot_page" in result

    def test_page_out_of_range_returns_error(self, pdf_path: Path) -> None:
        result = _read_page_layout_impl(pdf_path, 3)

        assert result.startswith("Error:")
        assert "[1, 2]" in result

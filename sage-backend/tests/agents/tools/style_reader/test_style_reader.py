from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest

from agents.tools.style_reader.read_thesis_style_tool import (
    ParagraphStyle,
    ThesisStyle,
    build_paragraph,
    read_page,
    read_thesis_style,
)

# =============================================================================
# Test Constants
# =============================================================================

TEST_PAGE_NUMBER = 3
TEXT_BLOCK_TYPE = 0
IMAGE_BLOCK_TYPE = 1

# =============================================================================
# Test Helpers
# =============================================================================


def make_span(text: str, font: str = "Arial", size: float = 12.0) -> dict[str, Any]:
    """Create a PyMuPDF-style span dict."""
    return {"text": text, "font": font, "size": size}


def make_block(
    lines: list[list[dict[str, Any]]],
    block_type: int = TEXT_BLOCK_TYPE,
) -> dict[str, Any]:
    """Create a PyMuPDF-style block dict from a list of spans-per-line."""
    return {
        "type": block_type,
        "lines": [{"spans": spans} for spans in lines],
    }


def make_mock_page(blocks: list[dict[str, Any]]) -> MagicMock:
    """Create a mock PyMuPDF page returning the given blocks."""
    mock_page = MagicMock()
    mock_page.get_text.return_value = {"blocks": blocks}
    return mock_page


def make_mock_doc(pages: list[MagicMock]) -> MagicMock:
    """Create a mock PyMuPDF document that supports context manager and iteration."""
    mock_doc = MagicMock()
    mock_doc.__enter__.return_value = mock_doc
    mock_doc.__exit__.return_value = None
    mock_doc.__iter__.return_value = iter(pages)
    return mock_doc


# =============================================================================
# read_thesis_style Tests
# =============================================================================


class TestReadThesisStyle:
    def test_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError):
            read_thesis_style("/nonexistent/file.pdf")

    def test_with_path_object(self) -> None:
        with pytest.raises(FileNotFoundError):
            read_thesis_style(Path("/nonexistent/file.pdf"))

    @patch("agents.tools.style_reader.read_thesis_style_tool.pymupdf.open")
    def test_invalid_pdf(self, mock_pymupdf_open: Mock, tmp_path: Path) -> None:
        fake_pdf = tmp_path / "invalid.pdf"
        fake_pdf.write_text("not a pdf")

        mock_pymupdf_open.side_effect = Exception("Invalid PDF")

        with pytest.raises(ValueError, match="無法讀取 PDF 檔案"):
            read_thesis_style(fake_pdf)

    @patch("agents.tools.style_reader.read_thesis_style_tool.pymupdf.open")
    def test_success(self, mock_pymupdf_open: Mock, tmp_path: Path) -> None:
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        mock_page = make_mock_page(
            [make_block([[make_span("Hello", "Arial", 12.0)]])],
        )
        mock_pymupdf_open.return_value = make_mock_doc([mock_page])

        result = read_thesis_style(test_pdf)

        assert isinstance(result, ThesisStyle)
        assert len(result.paragraphs) == 1
        assert result.paragraphs[0].page_number == 1
        assert "Hello" in result.paragraphs[0].text
        assert "Arial (12pt)" in result.paragraphs[0].font_summary

    @patch("agents.tools.style_reader.read_thesis_style_tool.pymupdf.open")
    def test_multiple_pages_page_numbers(
        self,
        mock_pymupdf_open: Mock,
        tmp_path: Path,
    ) -> None:
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        pages = [
            make_mock_page([make_block([[make_span("Page1")]])]),
            make_mock_page([make_block([[make_span("Page2")]])]),
            make_mock_page([make_block([[make_span("Page3")]])]),
        ]
        mock_pymupdf_open.return_value = make_mock_doc(pages)

        result = read_thesis_style(test_pdf)

        assert [p.page_number for p in result.paragraphs] == [1, 2, 3]


# =============================================================================
# read_page Tests
# =============================================================================


class TestReadPage:
    def test_empty_blocks(self) -> None:
        mock_page = make_mock_page([])
        assert read_page(mock_page, 1) == []

    def test_skips_image_blocks(self) -> None:
        mock_page = make_mock_page(
            [
                make_block([[make_span("Text")]], block_type=TEXT_BLOCK_TYPE),
                make_block([], block_type=IMAGE_BLOCK_TYPE),
            ],
        )
        result = read_page(mock_page, 1)
        assert len(result) == 1
        assert "Text" in result[0].text

    def test_skips_blocks_with_no_text(self) -> None:
        mock_page = make_mock_page([make_block([[make_span("")]])])
        assert read_page(mock_page, 1) == []

    def test_assigns_page_number(self) -> None:
        mock_page = make_mock_page([make_block([[make_span("Para")]])])
        result = read_page(mock_page, TEST_PAGE_NUMBER)
        assert result[0].page_number == TEST_PAGE_NUMBER

    def test_multiple_blocks_become_multiple_paragraphs(self) -> None:
        mock_page = make_mock_page(
            [
                make_block([[make_span("First")]]),
                make_block([[make_span("Second")]]),
            ],
        )
        result = read_page(mock_page, 1)
        assert "First" in result[0].text
        assert "Second" in result[1].text


# =============================================================================
# build_paragraph Tests
# =============================================================================


class TestBuildParagraph:
    def test_basic(self) -> None:
        block = make_block([[make_span("Hello", "Arial", 12.0)]])
        paragraph = build_paragraph(block, page_number=1)

        assert paragraph is not None
        assert isinstance(paragraph, ParagraphStyle)
        assert "Hello" in paragraph.text
        assert paragraph.page_number == 1
        assert paragraph.font_summary == ["Arial (12pt)"]

    def test_multiple_lines(self) -> None:
        block = make_block(
            [
                [make_span("First", "Times", 14.0)],
                [make_span("Second", "Times", 14.0)],
            ],
        )
        paragraph = build_paragraph(block, page_number=1)

        assert paragraph is not None
        assert "First" in paragraph.text
        assert "Second" in paragraph.text
        assert paragraph.font_summary == ["Times (14pt)"]

    def test_mixed_fonts(self) -> None:
        block = make_block(
            [
                [
                    make_span("Mixed", "Arial", 12.0),
                    make_span("Fonts", "Times", 12.0),
                    make_span("Big", "Arial", 14.0),
                ],
            ],
        )
        paragraph = build_paragraph(block, page_number=1)

        assert paragraph is not None
        assert paragraph.font_summary == [
            "Arial (12pt)",
            "Arial (14pt)",
            "Times (12pt)",
        ]

    def test_empty_block_returns_none(self) -> None:
        block = make_block([])
        assert build_paragraph(block, page_number=1) is None

    def test_block_with_only_empty_spans_returns_none(self) -> None:
        block = make_block([[make_span(""), make_span("")]])
        assert build_paragraph(block, page_number=1) is None

    def test_missing_font_and_size_defaults(self) -> None:
        block = {"type": TEXT_BLOCK_TYPE, "lines": [{"spans": [{"text": "Plain"}]}]}
        paragraph = build_paragraph(block, page_number=1)

        assert paragraph is not None
        assert paragraph.font_summary == ["Unknown (0pt)"]

    def test_assigns_page_number(self) -> None:
        block = make_block([[make_span("Text")]])
        paragraph = build_paragraph(block, page_number=TEST_PAGE_NUMBER)

        assert paragraph is not None
        assert paragraph.page_number == TEST_PAGE_NUMBER

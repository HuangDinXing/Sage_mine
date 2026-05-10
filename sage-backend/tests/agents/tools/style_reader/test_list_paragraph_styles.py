from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest

from agents.tools.style_reader.list_paragraph_styles import (
    _NO_PARAGRAPHS_MSG,
    Paragraph,
    _build_paragraph,
    _list_paragraph_styles_impl,
)

# =============================================================================
# Fixtures
# =============================================================================

_TEXT_BLOCK_TYPE = 0
_IMAGE_BLOCK_TYPE = 1


def _span(text: str, font: str = "Arial", size: float = 12.0) -> dict[str, Any]:
    return {"text": text, "font": font, "size": size}


def _block(
    lines: list[list[dict[str, Any]]],
    block_type: int = _TEXT_BLOCK_TYPE,
) -> dict[str, Any]:
    return {
        "type": block_type,
        "lines": [{"spans": spans} for spans in lines],
    }


def _mock_page(blocks: list[dict[str, Any]]) -> MagicMock:
    page = MagicMock()
    page.get_text.return_value = {"blocks": blocks}
    return page


def _mock_doc(pages: list[MagicMock]) -> MagicMock:
    doc = MagicMock()
    doc.__enter__.return_value = doc
    doc.__exit__.return_value = None
    doc.__iter__.return_value = iter(pages)
    return doc


def _make_pdf(tmp_path: Path) -> Path:
    pdf = tmp_path / "test.pdf"
    pdf.write_text("fake pdf")
    return pdf


# =============================================================================
# Tests
# =============================================================================


class TestBuildParagraph:
    def test_single_span_block_returns_paragraph(self) -> None:
        block = _block([[_span("Hello", "Arial", 12.0)]])

        assert _build_paragraph(block, page_number=1) == Paragraph(
            text="Hello",
            font_summary=["Arial (12pt)"],
            page_number=1,
        )

    def test_empty_block_returns_none(self) -> None:
        assert _build_paragraph(_block([]), page_number=1) is None

    def test_only_empty_spans_returns_none(self) -> None:
        block = _block([[_span(""), _span("")]])

        assert _build_paragraph(block, page_number=1) is None

    def test_multi_line_text_joined_with_spaces(self) -> None:
        block = _block(
            [
                [_span("First", "Times", 14.0)],
                [_span("Last", "Times", 14.0)],
            ],
        )

        assert _build_paragraph(block, page_number=2) == Paragraph(
            text="First Last",
            font_summary=["Times (14pt)"],
            page_number=2,
        )

    def test_mixed_fonts_dedup_and_sorted(self) -> None:
        block = _block(
            [
                [
                    _span("a", "Arial", 12.0),
                    _span("b", "Times", 12.0),
                    _span("c", "Arial", 14.0),
                    _span("d", "Arial", 12.0),
                ],
            ],
        )

        result = _build_paragraph(block, page_number=1)

        assert result is not None
        assert result.font_summary == [
            "Arial (12pt)",
            "Arial (14pt)",
            "Times (12pt)",
        ]

    def test_long_text_is_truncated_with_ellipsis(self) -> None:
        block = _block([[_span("abcdefghijklmnop")]])

        result = _build_paragraph(block, page_number=1)

        assert result is not None
        assert result.text == "abcdefghij..."

    def test_text_at_preview_limit_is_kept_whole(self) -> None:
        block = _block([[_span("0123456789")]])

        result = _build_paragraph(block, page_number=1)

        assert result is not None
        assert result.text == "0123456789"

    def test_missing_font_and_size_default(self) -> None:
        block = {
            "type": _TEXT_BLOCK_TYPE,
            "lines": [{"spans": [{"text": "Plain"}]}],
        }

        result = _build_paragraph(block, page_number=1)

        assert result is not None
        assert result.font_summary == ["Unknown (0pt)"]


class TestListParagraphStylesImpl:
    def test_missing_file_raises_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError, match="PDF 檔案不存在"):
            _list_paragraph_styles_impl("/nonexistent/file.pdf")

    @patch("agents.tools.style_reader.list_paragraph_styles.pymupdf.open")
    def test_pdf_open_error_raises_value_error(
        self,
        mock_open: Mock,
        tmp_path: Path,
    ) -> None:
        pdf = _make_pdf(tmp_path)
        mock_open.side_effect = RuntimeError("corrupt")

        with pytest.raises(ValueError, match="無法讀取 PDF 檔案"):
            _list_paragraph_styles_impl(pdf)

    @patch("agents.tools.style_reader.list_paragraph_styles.pymupdf.open")
    def test_no_paragraphs_returns_empty_message(
        self,
        mock_open: Mock,
        tmp_path: Path,
    ) -> None:
        pdf = _make_pdf(tmp_path)
        mock_open.return_value = _mock_doc([_mock_page([])])

        assert _list_paragraph_styles_impl(pdf) == _NO_PARAGRAPHS_MSG

    @patch("agents.tools.style_reader.list_paragraph_styles.pymupdf.open")
    def test_image_blocks_are_skipped(
        self,
        mock_open: Mock,
        tmp_path: Path,
    ) -> None:
        pdf = _make_pdf(tmp_path)
        mock_open.return_value = _mock_doc(
            [
                _mock_page(
                    [
                        _block([], block_type=_IMAGE_BLOCK_TYPE),
                        _block([[_span("Real", "Arial", 12.0)]]),
                    ],
                ),
            ],
        )

        assert _list_paragraph_styles_impl(pdf) == "p1 [Arial (12pt)]: Real"

    @patch("agents.tools.style_reader.list_paragraph_styles.pymupdf.open")
    def test_multi_page_output_uses_template_per_paragraph(
        self,
        mock_open: Mock,
        tmp_path: Path,
    ) -> None:
        pdf = _make_pdf(tmp_path)
        mock_open.return_value = _mock_doc(
            [
                _mock_page(
                    [
                        _block([[_span("First", "Arial", 12.0)]]),
                        _block([[_span("Second", "Times", 14.0)]]),
                    ],
                ),
                _mock_page([_block([[_span("Third", "Arial", 12.0)]])]),
            ],
        )

        expected = (
            "p1 [Arial (12pt)]: First\n"
            "p1 [Times (14pt)]: Second\n"
            "p2 [Arial (12pt)]: Third"
        )
        assert _list_paragraph_styles_impl(pdf) == expected

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest

from agents.tools.style_reader.read_thesis_style_tool import (
    DEFAULT_LINE_HEIGHT,
    ParagraphStyle,
    StyleReaderConfig,
    ThesisStyle,
    calculate_average_line_height,
    calculate_line_spacing,
    create_paragraph,
    detect_paragraphs,
    group_words_into_lines,
    has_font_size_change,
    has_indentation_change,
    has_large_spacing,
    is_new_paragraph,
    read_page,
    read_thesis_style,
)

# =============================================================================
# Test Constants
# =============================================================================

DEFAULT_Y_TOLERANCE = 3.0
DEFAULT_X_TOLERANCE = 3.0
DEFAULT_PARAGRAPH_SPACING_FACTOR = 1.8
CUSTOM_Y_TOLERANCE = 5.0
CUSTOM_X_TOLERANCE = 2.5
CUSTOM_PARAGRAPH_SPACING_FACTOR = 2.0
TEST_PAGE_NUMBER = 3

# Expected counts
EXPECTED_WORD_COUNT_TWO = 2
EXPECTED_WORD_COUNT_THREE = 3
EXPECTED_LINE_COUNT_TWO = 2
EXPECTED_PARAGRAPH_COUNT_TWO = 2

# Expected measurements
EXPECTED_LINE_HEIGHT = 12.0
EXPECTED_LINE_SPACING = 8.0

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def default_config() -> StyleReaderConfig:
    """Default configuration for style reader."""
    return StyleReaderConfig()


@pytest.fixture
def custom_config() -> StyleReaderConfig:
    """Custom configuration for style reader."""
    return StyleReaderConfig(
        y_tolerance=CUSTOM_Y_TOLERANCE,
        x_tolerance=CUSTOM_X_TOLERANCE,
        paragraph_spacing_factor=CUSTOM_PARAGRAPH_SPACING_FACTOR,
    )


# =============================================================================
# Test Helpers
# =============================================================================


def create_word(
    text: str,
    top: float = 100.0,
    x0: float = 50.0,
    **kwargs: float | list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Create a word dictionary for testing."""
    word: dict[str, Any] = {"text": text, "top": top, "x0": x0}
    word.update({k: v for k, v in kwargs.items() if v is not None})
    return word


def create_char(
    text: str,
    fontname: str = "Arial",
    size: float = 12.0,
    **kwargs: float,
) -> dict[str, Any]:
    """Create a character dictionary for testing."""
    return {
        "text": text,
        "fontname": fontname,
        "size": size,
        "x0": kwargs.get("x0", 0.0),
        "x1": kwargs.get("x1", 10.0),
        "top": kwargs.get("top", 100.0),
        "bottom": kwargs.get("bottom", 112.0),
    }


def create_mock_page(words: list[dict[str, Any]]) -> MagicMock:
    """Create a mock PDF page."""
    mock_page = MagicMock()
    mock_page.dedupe_chars.return_value = mock_page
    mock_page.extract_words.return_value = words
    return mock_page


# =============================================================================
# StyleReaderConfig Tests
# =============================================================================


class TestStyleReaderConfig:
    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = StyleReaderConfig()
        assert config.y_tolerance == DEFAULT_Y_TOLERANCE
        assert config.x_tolerance == DEFAULT_X_TOLERANCE
        assert config.paragraph_spacing_factor == DEFAULT_PARAGRAPH_SPACING_FACTOR

    def test_custom_values(self) -> None:
        """Test custom configuration values."""
        config = StyleReaderConfig(
            y_tolerance=CUSTOM_Y_TOLERANCE,
            x_tolerance=CUSTOM_X_TOLERANCE,
            paragraph_spacing_factor=CUSTOM_PARAGRAPH_SPACING_FACTOR,
        )
        assert config.y_tolerance == CUSTOM_Y_TOLERANCE
        assert config.x_tolerance == CUSTOM_X_TOLERANCE
        assert config.paragraph_spacing_factor == CUSTOM_PARAGRAPH_SPACING_FACTOR

    def test_immutability(self) -> None:
        """Test that config is immutable (frozen dataclass)."""
        config = StyleReaderConfig()
        with pytest.raises(AttributeError):
            config.y_tolerance = 5.0  # type: ignore[misc]


# =============================================================================
# read_thesis_style Tests
# =============================================================================


class TestReadThesisStyle:
    def test_file_not_found(self) -> None:
        """Test reading non-existent file."""
        with pytest.raises(FileNotFoundError):
            read_thesis_style("/nonexistent/file.pdf")

    def test_with_path_object(self) -> None:
        """Test reading with Path object."""
        with pytest.raises(FileNotFoundError):
            read_thesis_style(Path("/nonexistent/file.pdf"))

    @patch("agents.tools.style_reader.read_thesis_style_tool.pdfplumber.open")
    def test_invalid_pdf(
        self,
        mock_pdfplumber_open: Mock,
        tmp_path: Path,
    ) -> None:
        """Test reading invalid PDF file."""
        fake_pdf = tmp_path / "invalid.pdf"
        fake_pdf.write_text("not a pdf")

        mock_pdfplumber_open.side_effect = Exception("Invalid PDF")

        with pytest.raises(ValueError, match="無法讀取 PDF 檔案"):
            read_thesis_style(fake_pdf)

    @patch("agents.tools.style_reader.read_thesis_style_tool.pdfplumber.open")
    def test_success(
        self,
        mock_pdfplumber_open: Mock,
        tmp_path: Path,
    ) -> None:
        """Test successful PDF reading."""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        mock_page = create_mock_page(
            [
                create_word(
                    "Hello",
                    top=100.0,
                    x0=50.0,
                    x1=100.0,
                    bottom=112.0,
                    chars=[create_char("H", "Arial", 12.0, x0=50.0, x1=60.0)],
                ),
            ],
        )

        mock_pdf = MagicMock()
        mock_pdf.pages = [mock_page]
        mock_pdfplumber_open.return_value.__enter__.return_value = mock_pdf

        result = read_thesis_style(test_pdf)

        assert isinstance(result, ThesisStyle)
        assert len(result.paragraphs) > 0
        assert result.paragraphs[0].page_number == 1


# =============================================================================
# read_page Tests
# =============================================================================


class TestReadPage:
    def test_empty_page(self, default_config: StyleReaderConfig) -> None:
        """Test reading empty page."""
        mock_page = create_mock_page([])
        result = read_page(mock_page, 1, default_config)
        assert result == []

    def test_none_page(self, default_config: StyleReaderConfig) -> None:
        """Test reading None page."""
        result = read_page(None, 1, default_config)
        assert result == []

    def test_success(self, default_config: StyleReaderConfig) -> None:
        """Test successful page reading."""
        mock_page = create_mock_page(
            [
                create_word(
                    "Paragraph",
                    top=100.0,
                    x0=50.0,
                    x1=150.0,
                    bottom=112.0,
                    chars=[create_char("P", "Times", 14.0, x0=50.0, x1=60.0)],
                ),
            ],
        )

        result = read_page(mock_page, TEST_PAGE_NUMBER, default_config)

        assert len(result) > 0
        assert result[0].page_number == TEST_PAGE_NUMBER
        assert "Paragraph" in result[0].text


# =============================================================================
# group_words_into_lines Tests
# =============================================================================


class TestGroupWordsIntoLines:
    def test_empty(self) -> None:
        """Test empty word list."""
        assert group_words_into_lines([], y_tolerance=3.0) == []

    def test_single_word(self) -> None:
        """Test single word."""
        words = [create_word("Solo", top=100.0, x0=50.0)]
        lines = group_words_into_lines(words, y_tolerance=3.0)
        assert len(lines) == 1
        assert len(lines[0]) == 1
        assert lines[0][0]["text"] == "Solo"

    def test_single_line(self) -> None:
        """Test words on single line."""
        words = [
            create_word("Hello", top=100.0, x0=50.0),
            create_word("World", top=100.5, x0=80.0),
            create_word("Test", top=101.0, x0=120.0),
        ]
        lines = group_words_into_lines(words, y_tolerance=DEFAULT_Y_TOLERANCE)
        assert len(lines) == 1
        assert len(lines[0]) == EXPECTED_WORD_COUNT_THREE

    def test_multiple_lines(self) -> None:
        """Test words on multiple lines."""
        words = [
            create_word("Line1", top=100.0, x0=50.0),
            create_word("Line2", top=120.0, x0=50.0),
            create_word("Line3", top=140.0, x0=50.0),
        ]
        lines = group_words_into_lines(words, y_tolerance=DEFAULT_Y_TOLERANCE)
        assert len(lines) == EXPECTED_WORD_COUNT_THREE
        assert lines[0][0]["text"] == "Line1"
        assert lines[1][0]["text"] == "Line2"
        assert lines[2][0]["text"] == "Line3"

    def test_boundary_tolerance(self) -> None:
        """Test boundary tolerance."""
        words = [
            create_word("Word1", top=100.0, x0=50.0),
            create_word("Word2", top=103.0, x0=80.0),  # Within tolerance
            create_word("Word3", top=107.0, x0=110.0),  # Exceeds tolerance
        ]
        lines = group_words_into_lines(words, y_tolerance=DEFAULT_Y_TOLERANCE)
        assert len(lines) == EXPECTED_LINE_COUNT_TWO
        assert len(lines[0]) == EXPECTED_WORD_COUNT_TWO
        assert len(lines[1]) == 1


# =============================================================================
# detect_paragraphs Tests
# =============================================================================


class TestDetectParagraphs:
    def test_empty(self) -> None:
        """Test empty line list."""
        assert detect_paragraphs([], paragraph_spacing_factor=1.8) == []

    def test_single_line(self) -> None:
        """Test single line paragraph."""
        lines = [[create_word("Single", top=100.0, x0=50.0, size=12.0, bottom=112.0)]]
        paragraphs = detect_paragraphs(lines, paragraph_spacing_factor=1.8)
        assert len(paragraphs) == 1
        assert "Single" in paragraphs[0].text

    def test_multiple_paragraphs(self) -> None:
        """Test multiple paragraphs."""
        lines = [
            [create_word("Para1Line1", top=100.0, x0=50.0, bottom=112.0, size=12.0)],
            [create_word("Para1Line2", top=115.0, x0=50.0, bottom=127.0, size=12.0)],
            [create_word("Para2Line1", top=150.0, x0=50.0, bottom=162.0, size=12.0)],
        ]
        paragraphs = detect_paragraphs(lines, paragraph_spacing_factor=DEFAULT_PARAGRAPH_SPACING_FACTOR)
        assert len(paragraphs) == EXPECTED_PARAGRAPH_COUNT_TWO
        assert "Para1Line1" in paragraphs[0].text
        assert "Para2Line1" in paragraphs[1].text


# =============================================================================
# is_new_paragraph Tests
# =============================================================================


class TestIsNewParagraph:
    def test_by_spacing(self) -> None:
        """Test new paragraph by spacing."""
        prev_line = [{"x0": 50.0, "size": 12.0}]
        current_line = [{"x0": 50.0, "size": 12.0}]

        # Large spacing -> new paragraph
        assert (
            is_new_paragraph(
                prev_line,
                current_line,
                25.0,
                12.0,
                DEFAULT_PARAGRAPH_SPACING_FACTOR,
            )
            is True
        )

        # Small spacing -> same paragraph
        assert (
            is_new_paragraph(
                prev_line,
                current_line,
                10.0,
                12.0,
                DEFAULT_PARAGRAPH_SPACING_FACTOR,
            )
            is False
        )

    def test_by_indentation(self) -> None:
        """Test new paragraph by indentation."""
        prev_line = [{"x0": 50.0, "size": 12.0}]
        current_line = [{"x0": 70.0, "size": 12.0}]

        assert (
            is_new_paragraph(
                prev_line,
                current_line,
                5.0,
                12.0,
                DEFAULT_PARAGRAPH_SPACING_FACTOR,
            )
            is True
        )

    def test_by_font_size(self) -> None:
        """Test new paragraph by font size change."""
        prev_line = [{"x0": 50.0, "size": 12.0}]
        current_line = [{"x0": 50.0, "size": 16.0}]

        assert (
            is_new_paragraph(
                prev_line,
                current_line,
                5.0,
                12.0,
                DEFAULT_PARAGRAPH_SPACING_FACTOR,
            )
            is True
        )

    def test_empty_lines(self) -> None:
        """Test with empty lines."""
        assert (
            is_new_paragraph(
                [],
                [],
                10.0,
                12.0,
                DEFAULT_PARAGRAPH_SPACING_FACTOR,
            )
            is False
        )


# =============================================================================
# create_paragraph Tests
# =============================================================================


class TestCreateParagraph:
    def test_basic(self) -> None:
        """Test basic paragraph creation."""
        para_lines = [
            [
                create_word(
                    "Hello",
                    top=100.0,
                    x0=50.0,
                    x1=100.0,
                    bottom=112.0,
                    chars=[
                        create_char("H", "Arial", 12.0, x0=50.0, x1=60.0),
                        create_char("e", "Arial", 12.0, x0=60.0, x1=70.0),
                    ],
                ),
            ],
        ]

        paragraph = create_paragraph(para_lines)

        assert isinstance(paragraph, ParagraphStyle)
        assert "Hello" in paragraph.text
        assert paragraph.page_number == 1
        assert "Arial (12pt)" in paragraph.font_summary

    def test_multiple_lines(self) -> None:
        """Test multi-line paragraph creation."""
        para_lines = [
            [
                create_word(
                    "First", top=100.0, x0=50.0, chars=[create_char("F", "Times", 14.0)],
                ),
            ],
            [
                create_word(
                    "Second",
                    top=120.0,
                    x0=50.0,
                    chars=[create_char("S", "Times", 14.0)],
                ),
            ],
        ]

        paragraph = create_paragraph(para_lines)

        assert "First" in paragraph.text
        assert "Second" in paragraph.text
        assert len(paragraph.font_summary) >= 1

    def test_mixed_fonts(self) -> None:
        """Test paragraph with mixed fonts."""
        para_lines = [
            [
                create_word(
                    "Mixed",
                    top=100.0,
                    x0=50.0,
                    chars=[
                        create_char("M", "Arial", 12.0),
                        create_char("i", "Times", 12.0),
                        create_char("x", "Arial", 14.0),
                    ],
                ),
            ],
        ]

        paragraph = create_paragraph(para_lines)

        assert len(paragraph.font_summary) == EXPECTED_WORD_COUNT_THREE
        assert "Arial (12pt)" in paragraph.font_summary
        assert "Times (12pt)" in paragraph.font_summary
        assert "Arial (14pt)" in paragraph.font_summary

    def test_no_chars(self) -> None:
        """Test paragraph without char information."""
        para_lines = [[create_word("NoChars", top=100.0, x0=50.0)]]

        paragraph = create_paragraph(para_lines)

        assert "NoChars" in paragraph.text
        assert paragraph.font_summary == []


# =============================================================================
# calculate_average_line_height Tests
# =============================================================================


class TestCalculateAverageLineHeight:
    def test_empty(self) -> None:
        """Test empty line list."""
        assert calculate_average_line_height([]) == DEFAULT_LINE_HEIGHT

    def test_single_line(self) -> None:
        """Test single line."""
        lines = [[{"top": 100.0, "bottom": 112.0}]]
        assert calculate_average_line_height(lines) == EXPECTED_LINE_HEIGHT

    def test_multiple_lines(self) -> None:
        """Test multiple lines."""
        lines = [
            [{"top": 100.0, "bottom": 112.0}],  # height 12
            [{"top": 200.0, "bottom": 214.0}],  # height 14
            [{"top": 300.0, "bottom": 310.0}],  # height 10
        ]
        assert calculate_average_line_height(lines) == EXPECTED_LINE_HEIGHT  # (12 + 14 + 10) / 3

    def test_invalid_data(self) -> None:
        """Test with invalid data."""
        lines = [[{"text": "no height"}]]
        assert calculate_average_line_height(lines) == DEFAULT_LINE_HEIGHT


# =============================================================================
# calculate_line_spacing Tests
# =============================================================================


class TestCalculateLineSpacing:
    def test_normal(self) -> None:
        """Test normal line spacing."""
        prev_line = [{"bottom": 112.0}]
        current_line = [{"top": 120.0}]
        assert calculate_line_spacing(prev_line, current_line) == EXPECTED_LINE_SPACING

    def test_no_gap(self) -> None:
        """Test no gap between lines."""
        prev_line = [{"bottom": 112.0}]
        current_line = [{"top": 112.0}]
        assert calculate_line_spacing(prev_line, current_line) == 0.0

    def test_overlap(self) -> None:
        """Test overlapping lines (negative spacing returns 0)."""
        prev_line = [{"bottom": 120.0}]
        current_line = [{"top": 115.0}]
        assert calculate_line_spacing(prev_line, current_line) == 0.0

    def test_empty_lines(self) -> None:
        """Test empty lines."""
        assert calculate_line_spacing([], []) == 0.0


# =============================================================================
# has_large_spacing Tests
# =============================================================================


class TestHasLargeSpacing:
    def test_true(self) -> None:
        """Test large spacing detection."""
        # avg_height=12.0, factor=1.8, threshold=21.6
        assert has_large_spacing(25.0, 12.0, 1.8) is True

    def test_false(self) -> None:
        """Test small spacing."""
        assert has_large_spacing(15.0, 12.0, 1.8) is False

    def test_boundary(self) -> None:
        """Test boundary value."""
        assert has_large_spacing(21.6, 12.0, 1.8) is False


# =============================================================================
# has_indentation_change Tests
# =============================================================================


class TestHasIndentationChange:
    def test_true(self) -> None:
        """Test indentation change detection."""
        prev_line = [{"x0": 50.0}]
        current_line = [{"x0": 70.0}]  # diff 20 > 5.0
        assert has_indentation_change(prev_line, current_line) is True

    def test_false(self) -> None:
        """Test no indentation change."""
        prev_line = [{"x0": 50.0}]
        current_line = [{"x0": 52.0}]  # diff 2 < 5.0
        assert has_indentation_change(prev_line, current_line) is False

    def test_empty(self) -> None:
        """Test empty lines."""
        assert has_indentation_change([], []) is False

    def test_multiple_words(self) -> None:
        """Test with multiple words (uses minimum x0)."""
        prev_line = [{"x0": 60.0}, {"x0": 50.0}, {"x0": 70.0}]  # min 50.0
        current_line = [{"x0": 65.0}, {"x0": 75.0}]  # min 65.0
        assert (
            has_indentation_change(prev_line, current_line) is True
        )  # |65-50|=15 > 5.0


# =============================================================================
# has_font_size_change Tests
# =============================================================================


class TestHasFontSizeChange:
    def test_true(self) -> None:
        """Test font size change detection."""
        prev_line = [{"size": 12.0}]
        current_line = [{"size": 16.0}]  # diff 4 > 1.0
        assert has_font_size_change(prev_line, current_line) is True

    def test_false(self) -> None:
        """Test no font size change."""
        prev_line = [{"size": 12.0}]
        current_line = [{"size": 12.5}]  # diff 0.5 < 1.0
        assert has_font_size_change(prev_line, current_line) is False

    def test_empty(self) -> None:
        """Test empty lines."""
        assert has_font_size_change([], []) is False

    def test_no_size_info(self) -> None:
        """Test without size information."""
        prev_line = [{"text": "no size"}]
        current_line = [{"text": "no size"}]
        assert has_font_size_change(prev_line, current_line) is False

    def test_multiple_sizes(self) -> None:
        """Test with multiple sizes (uses average)."""
        prev_line = [{"size": 12.0}, {"size": 12.0}, {"size": 12.0}]  # avg 12
        current_line = [{"size": 14.0}, {"size": 15.0}]  # avg 14.5
        assert (
            has_font_size_change(prev_line, current_line) is True
        )  # |14.5-12|=2.5 > 1.0

from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from agents.style_reader.models import (
    ParagraphStyle,
    ThesisStyle,
)
from agents.style_reader.style_reader import StyleReader

# Test constants
TEST_Y_TOLERANCE = 3.0
TEST_X_TOLERANCE = 3.0
TEST_PARAGRAPH_SPACING_FACTOR = 1.8
CUSTOM_Y_TOLERANCE = 5.0
CUSTOM_X_TOLERANCE = 2.5
CUSTOM_PARAGRAPH_SPACING_FACTOR = 2.0


class TestStyleReader:
    @pytest.fixture
    def style_reader(self) -> StyleReader:
        """建立測試用的樣式讀取器實例"""
        return StyleReader(
            y_tolerance=3.0,
            x_tolerance=3.0,
            paragraph_spacing_factor=1.8,
        )

    def test_initialization(self, style_reader: StyleReader) -> None:
        """測試樣式讀取器初始化"""
        assert style_reader.y_tolerance == 3.0
        assert style_reader.x_tolerance == 3.0
        assert style_reader.paragraph_spacing_factor == 1.8

    def test_initialization_custom_values(self) -> None:
        """測試自訂初始化參數"""
        reader = StyleReader(
            y_tolerance=5.0,
            x_tolerance=2.5,
            paragraph_spacing_factor=2.0,
        )
        assert reader.y_tolerance == 5.0
        assert reader.x_tolerance == 2.5
        assert reader.paragraph_spacing_factor == 2.0

    def test_read_file_not_found(self, style_reader: StyleReader) -> None:
        """測試讀取不存在的檔案"""
        with pytest.raises(FileNotFoundError):
            style_reader.read("/nonexistent/file.pdf")

    def test_read_with_path_object(self, style_reader: StyleReader) -> None:
        """測試使用 Path 物件讀取檔案"""
        non_existent_path = Path("/nonexistent/file.pdf")
        with pytest.raises(FileNotFoundError):
            style_reader.read(non_existent_path)

    @patch("agents.style_reader.style_reader.pdfplumber.open")
    def test_read_invalid_pdf(
        self,
        mock_pdfplumber_open: Mock,
        style_reader: StyleReader,
        tmp_path: Path,
    ) -> None:
        """測試讀取無效的 PDF 檔案"""
        # 建立一個假的 PDF 檔案
        fake_pdf = tmp_path / "invalid.pdf"
        fake_pdf.write_text("not a pdf")

        # 模擬 pdfplumber 拋出錯誤
        mock_pdfplumber_open.side_effect = Exception("Invalid PDF")

        with pytest.raises(ValueError, match="無法讀取 PDF 檔案"):
            style_reader.read(fake_pdf)

    @patch("agents.style_reader.style_reader.pdfplumber.open")
    def test_read_success(
        self,
        mock_pdfplumber_open: Mock,
        style_reader: StyleReader,
        tmp_path: Path,
    ) -> None:
        """測試成功讀取 PDF 檔案"""
        # 建立測試檔案
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        # 模擬 PDF 頁面
        mock_page = MagicMock()
        mock_page.dedupe_chars.return_value = mock_page
        mock_page.extract_words.return_value = [
            {
                "text": "Hello",
                "top": 100.0,
                "x0": 50.0,
                "x1": 100.0,
                "bottom": 112.0,
                "chars": [
                    {
                        "text": "H",
                        "fontname": "Arial",
                        "size": 12.0,
                        "x0": 50.0,
                        "x1": 60.0,
                        "top": 100.0,
                        "bottom": 112.0,
                    },
                ],
            },
        ]

        mock_pdf = MagicMock()
        mock_pdf.pages = [mock_page]
        mock_pdfplumber_open.return_value.__enter__.return_value = mock_pdf

        result = style_reader.read(test_pdf)

        assert isinstance(result, ThesisStyle)
        assert len(result.paragraphs) > 0
        assert result.paragraphs[0].page_number == 1

    def test_read_page_empty(self, style_reader: StyleReader) -> None:
        """測試讀取空頁面"""
        mock_page = MagicMock()
        mock_page.dedupe_chars.return_value = mock_page
        mock_page.extract_words.return_value = []

        result = style_reader.read_page(mock_page, 1)

        assert result == []

    def test_read_page_none(self, style_reader: StyleReader) -> None:
        """測試讀取 None 頁面"""
        result = style_reader.read_page(None, 1)  # type: ignore[arg-type]
        assert result == []

    def test_read_page_success(self, style_reader: StyleReader) -> None:
        """測試成功讀取頁面"""
        mock_page = MagicMock()
        mock_page.dedupe_chars.return_value = mock_page
        mock_page.extract_words.return_value = [
            {
                "text": "Paragraph",
                "top": 100.0,
                "x0": 50.0,
                "x1": 150.0,
                "bottom": 112.0,
                "chars": [
                    {
                        "text": "P",
                        "fontname": "Times",
                        "size": 14.0,
                        "x0": 50.0,
                        "x1": 60.0,
                        "top": 100.0,
                        "bottom": 112.0,
                    },
                ],
            },
        ]

        result = style_reader.read_page(mock_page, 3)

        assert len(result) > 0
        assert result[0].page_number == 3
        assert "Paragraph" in result[0].text

    def test_group_words_into_lines_empty(self, style_reader: StyleReader) -> None:
        """測試空字詞列表"""
        lines = style_reader._group_words_into_lines([])
        assert lines == []

    def test_group_words_into_lines_single_word(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試單一字詞"""
        words = [{"text": "Solo", "top": 100.0, "x0": 50.0}]
        lines = style_reader._group_words_into_lines(words)
        assert len(lines) == 1
        assert len(lines[0]) == 1
        assert lines[0][0]["text"] == "Solo"

    def test_group_words_into_lines_single_line(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試單行字詞分組"""
        words = [
            {"text": "Hello", "top": 100.0, "x0": 50.0},
            {"text": "World", "top": 100.5, "x0": 80.0},
            {"text": "Test", "top": 101.0, "x0": 120.0},
        ]
        lines = style_reader._group_words_into_lines(words)
        assert len(lines) == 1
        assert len(lines[0]) == 3

    def test_group_words_into_lines_multiple_lines(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試多行字詞分組"""
        words = [
            {"text": "Line1", "top": 100.0, "x0": 50.0},
            {"text": "Line2", "top": 120.0, "x0": 50.0},
            {"text": "Line3", "top": 140.0, "x0": 50.0},
        ]
        lines = style_reader._group_words_into_lines(words)
        assert len(lines) == 3
        assert lines[0][0]["text"] == "Line1"
        assert lines[1][0]["text"] == "Line2"
        assert lines[2][0]["text"] == "Line3"

    def test_group_words_into_lines_boundary_tolerance(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試邊界容差判斷"""
        # 設定 y_tolerance = 3.0
        # 注意: 判斷是基於與前一個字詞的距離
        words = [
            {"text": "Word1", "top": 100.0, "x0": 50.0},
            {"text": "Word2", "top": 103.0, "x0": 80.0},  # 與 Word1 距離 3.0，在容差內
            {"text": "Word3", "top": 107.0, "x0": 110.0},  # 與 Word2 距離 4.0，超過容差
        ]
        lines = style_reader._group_words_into_lines(words)
        assert len(lines) == 2
        assert len(lines[0]) == 2  # Word1 和 Word2 在同一行
        assert len(lines[1]) == 1  # Word3 在新行

    def test_detect_paragraphs_empty(self, style_reader: StyleReader) -> None:
        """測試空行列表"""
        paragraphs = style_reader._detect_paragraphs([])
        assert paragraphs == []

    def test_detect_paragraphs_single_line(self, style_reader: StyleReader) -> None:
        """測試單行段落"""
        lines = [[{"text": "Single", "x0": 50.0, "size": 12.0, "bottom": 112.0}]]
        paragraphs = style_reader._detect_paragraphs(lines)
        assert len(paragraphs) == 1
        assert "Single" in paragraphs[0].text

    def test_detect_paragraphs_multiple_paragraphs(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試多個段落"""
        lines = [
            # 第一段 (兩行)
            [
                {
                    "text": "Para1Line1",
                    "x0": 50.0,
                    "top": 100.0,
                    "bottom": 112.0,
                    "size": 12.0,
                }
            ],
            [
                {
                    "text": "Para1Line2",
                    "x0": 50.0,
                    "top": 115.0,
                    "bottom": 127.0,
                    "size": 12.0,
                }
            ],
            # 第二段 (大間距)
            [
                {
                    "text": "Para2Line1",
                    "x0": 50.0,
                    "top": 150.0,
                    "bottom": 162.0,
                    "size": 12.0,
                }
            ],
        ]
        paragraphs = style_reader._detect_paragraphs(lines)
        assert len(paragraphs) == 2
        assert "Para1Line1" in paragraphs[0].text
        assert "Para2Line1" in paragraphs[1].text

    def test_is_new_paragraph_by_spacing(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試透過行間距判斷新段落"""
        prev_line = [{"x0": 50.0, "size": 12.0}]
        current_line = [{"x0": 50.0, "size": 12.0}]

        # 大間距 -> 新段落
        is_new = style_reader._is_new_paragraph(
            prev_line=prev_line,
            current_line=current_line,
            line_spacing=25.0,  # 大於 12.0 * 1.8
            avg_line_height=12.0,
        )
        assert is_new is True

        # 小間距 -> 同一段落
        is_new = style_reader._is_new_paragraph(
            prev_line=prev_line,
            current_line=current_line,
            line_spacing=10.0,  # 小於 12.0 * 1.8
            avg_line_height=12.0,
        )
        assert is_new is False

    def test_is_new_paragraph_by_indentation(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試透過縮排判斷新段落"""
        prev_line = [{"x0": 50.0, "size": 12.0}]
        current_line = [{"x0": 70.0, "size": 12.0}]  # 縮排

        is_new = style_reader._is_new_paragraph(
            prev_line=prev_line,
            current_line=current_line,
            line_spacing=5.0,
            avg_line_height=12.0,
        )
        assert is_new is True

    def test_is_new_paragraph_by_font_size(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試透過字體大小變化判斷新段落"""
        prev_line = [{"x0": 50.0, "size": 12.0}]
        current_line = [{"x0": 50.0, "size": 16.0}]  # 字體變大

        is_new = style_reader._is_new_paragraph(
            prev_line=prev_line,
            current_line=current_line,
            line_spacing=5.0,
            avg_line_height=12.0,
        )
        assert is_new is True

    def test_is_new_paragraph_empty_lines(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試空行處理"""
        result = style_reader._is_new_paragraph(
            prev_line=[],
            current_line=[],
            line_spacing=10.0,
            avg_line_height=12.0,
        )
        # 空行不應觸發任何條件
        assert result is False

    def test_create_paragraph(self, style_reader: StyleReader) -> None:
        """測試段落建立"""
        para_lines = [
            [
                {
                    "text": "Hello",
                    "x0": 50.0,
                    "x1": 100.0,
                    "top": 100.0,
                    "bottom": 112.0,
                    "chars": [
                        {
                            "text": "H",
                            "fontname": "Arial",
                            "size": 12.0,
                            "x0": 50.0,
                            "x1": 60.0,
                            "top": 100.0,
                            "bottom": 112.0,
                        },
                        {
                            "text": "e",
                            "fontname": "Arial",
                            "size": 12.0,
                            "x0": 60.0,
                            "x1": 70.0,
                            "top": 100.0,
                            "bottom": 112.0,
                        },
                    ],
                },
            ],
        ]

        paragraph = style_reader._create_paragraph(para_lines)

        assert isinstance(paragraph, ParagraphStyle)
        assert "Hello" in paragraph.text
        assert paragraph.page_number == 1
        assert "Arial (12pt)" in paragraph.font_summary
        assert isinstance(paragraph.font_summary, list)

    def test_create_paragraph_multiple_lines(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試建立多行段落"""
        para_lines = [
            [
                {
                    "text": "First",
                    "chars": [
                        {"text": "F", "fontname": "Times", "size": 14.0},
                    ],
                },
            ],
            [
                {
                    "text": "Second",
                    "chars": [
                        {"text": "S", "fontname": "Times", "size": 14.0},
                    ],
                },
            ],
        ]

        paragraph = style_reader._create_paragraph(para_lines)

        assert "First" in paragraph.text
        assert "Second" in paragraph.text
        assert len(paragraph.font_summary) >= 1

    def test_create_paragraph_mixed_fonts(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試混合字體段落"""
        para_lines = [
            [
                {
                    "text": "Mixed",
                    "chars": [
                        {"text": "M", "fontname": "Arial", "size": 12.0},
                        {"text": "i", "fontname": "Times", "size": 12.0},
                        {"text": "x", "fontname": "Arial", "size": 14.0},
                    ],
                },
            ],
        ]

        paragraph = style_reader._create_paragraph(para_lines)

        assert len(paragraph.font_summary) == 3
        assert "Arial (12pt)" in paragraph.font_summary
        assert "Times (12pt)" in paragraph.font_summary
        assert "Arial (14pt)" in paragraph.font_summary

    def test_create_paragraph_no_chars(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試無字元資訊的段落"""
        para_lines = [
            [
                {
                    "text": "NoChars",
                    # 沒有 chars 欄位
                },
            ],
        ]

        paragraph = style_reader._create_paragraph(para_lines)

        assert "NoChars" in paragraph.text
        assert paragraph.font_summary == []

    def test_calculate_average_line_height_empty(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試空行列表的平均行高"""
        avg_height = style_reader._calculate_average_line_height([])
        assert avg_height == StyleReader.DEFAULT_LINE_HEIGHT

    def test_calculate_average_line_height_single_line(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試單行的平均行高"""
        lines = [
            [{"top": 100.0, "bottom": 112.0}],
        ]
        avg_height = style_reader._calculate_average_line_height(lines)
        assert avg_height == 12.0

    def test_calculate_average_line_height_multiple_lines(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試多行的平均行高"""
        lines = [
            [{"top": 100.0, "bottom": 112.0}],  # 高度 12
            [{"top": 200.0, "bottom": 214.0}],  # 高度 14
            [{"top": 300.0, "bottom": 310.0}],  # 高度 10
        ]
        avg_height = style_reader._calculate_average_line_height(lines)
        assert avg_height == 12.0  # (12 + 14 + 10) / 3

    def test_calculate_average_line_height_invalid_data(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試無效資料的平均行高"""
        lines = [
            [{"text": "no height"}],  # 完全缺少 top 和 bottom
        ]
        avg_height = style_reader._calculate_average_line_height(lines)
        assert avg_height == StyleReader.DEFAULT_LINE_HEIGHT

    def test_calculate_line_spacing_normal(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試正常的行間距計算"""
        prev_line = [{"bottom": 112.0}]
        current_line = [{"top": 120.0}]

        spacing = style_reader._calculate_line_spacing(prev_line, current_line)

        assert spacing == 8.0

    def test_calculate_line_spacing_no_gap(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試無間距（緊鄰）"""
        prev_line = [{"bottom": 112.0}]
        current_line = [{"top": 112.0}]

        spacing = style_reader._calculate_line_spacing(prev_line, current_line)

        assert spacing == 0.0

    def test_calculate_line_spacing_overlap(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試重疊行（負間距應返回 0）"""
        prev_line = [{"bottom": 120.0}]
        current_line = [{"top": 115.0}]

        spacing = style_reader._calculate_line_spacing(prev_line, current_line)

        assert spacing == 0.0

    def test_calculate_line_spacing_empty_lines(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試空行的間距計算"""
        spacing = style_reader._calculate_line_spacing([], [])
        assert spacing == 0.0

    def test_has_large_spacing_true(self, style_reader: StyleReader) -> None:
        """測試判斷大間距為真"""
        # 平均行高 12.0, 因子 1.8, 閾值 = 21.6
        result = style_reader._has_large_spacing(
            line_spacing=25.0,
            avg_line_height=12.0,
        )
        assert result is True

    def test_has_large_spacing_false(self, style_reader: StyleReader) -> None:
        """測試判斷大間距為假"""
        result = style_reader._has_large_spacing(
            line_spacing=15.0,
            avg_line_height=12.0,
        )
        assert result is False

    def test_has_large_spacing_boundary(self, style_reader: StyleReader) -> None:
        """測試邊界值"""
        # 21.6 剛好在邊界
        result = style_reader._has_large_spacing(
            line_spacing=21.6,
            avg_line_height=12.0,
        )
        assert result is False  # 不大於，所以為 False

    def test_has_indentation_change_true(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試判斷有縮排變化"""
        prev_line = [{"x0": 50.0}]
        current_line = [{"x0": 70.0}]  # 差異 20 > 5.0

        result = style_reader._has_indentation_change(prev_line, current_line)

        assert result is True

    def test_has_indentation_change_false(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試判斷無縮排變化"""
        prev_line = [{"x0": 50.0}]
        current_line = [{"x0": 52.0}]  # 差異 2 < 5.0

        result = style_reader._has_indentation_change(prev_line, current_line)

        assert result is False

    def test_has_indentation_change_empty(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試空行的縮排判斷"""
        result = style_reader._has_indentation_change([], [])
        assert result is False

    def test_has_indentation_change_multiple_words(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試多字詞行的縮排判斷（使用最小 x0）"""
        prev_line = [{"x0": 60.0}, {"x0": 50.0}, {"x0": 70.0}]  # 最小 50.0
        current_line = [{"x0": 65.0}, {"x0": 75.0}]  # 最小 65.0

        result = style_reader._has_indentation_change(prev_line, current_line)

        assert result is True  # |65 - 50| = 15 > 5.0

    def test_has_font_size_change_true(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試判斷有字體大小變化"""
        prev_line = [{"size": 12.0}]
        current_line = [{"size": 16.0}]  # 差異 4 > 1.0

        result = style_reader._has_font_size_change(prev_line, current_line)

        assert result is True

    def test_has_font_size_change_false(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試判斷無字體大小變化"""
        prev_line = [{"size": 12.0}]
        current_line = [{"size": 12.5}]  # 差異 0.5 < 1.0

        result = style_reader._has_font_size_change(prev_line, current_line)

        assert result is False

    def test_has_font_size_change_empty(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試空行的字體大小判斷"""
        result = style_reader._has_font_size_change([], [])
        assert result is False

    def test_has_font_size_change_no_size_info(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試缺少字體大小資訊"""
        prev_line = [{"text": "no size"}]
        current_line = [{"text": "no size"}]

        result = style_reader._has_font_size_change(prev_line, current_line)

        assert result is False

    def test_has_font_size_change_multiple_sizes(
        self,
        style_reader: StyleReader,
    ) -> None:
        """測試多種字體大小（使用平均值）"""
        prev_line = [{"size": 12.0}, {"size": 12.0}, {"size": 12.0}]  # 平均 12
        current_line = [{"size": 14.0}, {"size": 15.0}]  # 平均 14.5

        result = style_reader._has_font_size_change(prev_line, current_line)

        assert result is True  # |14.5 - 12| = 2.5 > 1.0

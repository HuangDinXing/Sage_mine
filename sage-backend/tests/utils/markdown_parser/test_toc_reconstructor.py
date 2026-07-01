"""Characterization tests for the table-of-contents reconstructor.

Tests the pure parsing helpers directly (row -> entry, baseline grouping, title
detection) and the full ``reconstruct_toc_markdown`` orchestration with the
text-layer extraction stubbed, so the nested-list output format is locked without
depending on a specific PDF's fonts.
"""

import pymupdf
import pytest

from utils.markdown_parser.toc import reconstructor
from utils.markdown_parser.toc.reconstructor import (
    _find_heading,
    _group_rows,
    _is_dots,
    _join_line_chars,
    _join_wrapped_title,
    _merge_continuations,
    _parse_entry,
    reconstruct_toc_markdown,
)


def _entry(number: str, title: str, page: str = "", level: int = 1) -> dict[str, object]:
    return {"number": number, "title": title, "page": page, "level": level}

PAGE_WIDTH = 595.0


def _row(x0: float, text: str, y: float = 100.0) -> dict[str, object]:
    return {"x0": x0, "x1": x0 + 40, "y": y, "text": text}


def _char(c: str, x0: float, x1: float) -> dict[str, object]:
    return {"c": c, "bbox": (x0, 0.0, x1, 10.0)}


class TestJoinLineChars:
    """Restore a 、 a broken font mapping dropped, keyed on the glyph-width gap."""

    def test_dropped_separator_after_numeral_is_restored(self) -> None:
        # "一、緒論" extracted as 一(85-96.7) [~6pt gap] 緒(103-114.7) 論: the blank
        # where the 、 glyph was yields no char -> restore it from the gap.
        chars = [
            _char("一", 85.0, 96.7),
            _char("緒", 103.0, 114.7),
            _char("論", 114.7, 126.4),
        ]
        assert _join_line_chars(chars) == "一、緒論"

    def test_multi_glyph_numeral_run(self) -> None:
        chars = [
            _char("十", 85.0, 96.7),
            _char("二", 96.7, 108.4),
            _char("結", 115.0, 126.7),
            _char("論", 126.7, 138.4),
        ]
        assert _join_line_chars(chars) == "十二、結論"

    def test_adjacent_glyphs_are_not_separated(self) -> None:
        # A real word starting with 一 ("一些方法") has no glyph-width gap -> the
        # geometry signal is absent, so the text is left exactly as-is.
        chars = [
            _char("一", 85.0, 96.7),
            _char("些", 96.7, 108.4),
            _char("方", 108.4, 120.1),
            _char("法", 120.1, 131.8),
        ]
        assert _join_line_chars(chars) == "一些方法"

    def test_existing_separator_is_not_doubled(self) -> None:
        chars = [
            _char("一", 85.0, 96.7),
            _char("、", 96.7, 102.0),
            _char("緒", 103.0, 114.7),
            _char("論", 114.7, 126.4),
        ]
        assert _join_line_chars(chars) == "一、緒論"

    def test_non_numeral_leading_char_is_untouched(self) -> None:
        chars = [_char("研", 85.0, 96.7), _char("究", 103.0, 114.7)]
        assert _join_line_chars(chars) == "研究"


# A small TOC page worth of text-layer lines (title + 3 entries across 3 depths).
_TOC_LINES = [
    {"x0": 250, "x1": 300, "y": 72, "text": "目錄"},
    {"x0": 72, "x1": 120, "y": 120, "text": "摘要"},
    {"x0": 520, "x1": 530, "y": 120, "text": "i"},
    {"x0": 72, "x1": 160, "y": 150, "text": "一、緒論"},
    {"x0": 520, "x1": 530, "y": 150, "text": "1"},
    {"x0": 90, "x1": 120, "y": 180, "text": "1.1"},
    {"x0": 130, "x1": 250, "y": 180, "text": "研究背景"},
    {"x0": 520, "x1": 530, "y": 180, "text": "2"},
]


class TestIsDots:
    def test_dot_leaders_are_dots(self) -> None:
        assert _is_dots(". . . .") is True
        assert _is_dots("....") is True

    def test_text_is_not_dots(self) -> None:
        assert _is_dots("摘要") is False
        assert _is_dots("") is False


class TestParseEntry:
    def test_numbered_entry_depth_from_dot_count(self) -> None:
        cells = [_row(90, "1.1"), _row(130, "研究背景"), _row(520, "5")]
        entry = _parse_entry(cells, PAGE_WIDTH)
        assert entry == {
            "number": "1.1",
            "title": "研究背景",
            "page": "5",
            "level": 2,
        }

    def test_chapter_entry_without_number_is_top_level_verbatim(self) -> None:
        # A no-number chapter line is kept verbatim, so "一、緒論" keeps its 、
        # separator when it arrives as a single cell.
        cells = [_row(72, "一、緒論"), _row(520, "1")]
        entry = _parse_entry(cells, PAGE_WIDTH)
        assert entry == {
            "number": "",
            "title": "一、緒論",
            "page": "1",
            "level": 1,
        }

    def test_roman_page_number_is_extracted(self) -> None:
        cells = [_row(72, "摘要"), _row(520, "iv")]
        entry = _parse_entry(cells, PAGE_WIDTH)
        assert entry is not None
        assert entry["page"] == "iv"
        assert entry["title"] == "摘要"

    def test_left_aligned_number_is_not_treated_as_page(self) -> None:
        # A trailing token that is not right-aligned is part of the title, not a
        # page number.
        cells = [_row(72, "結論"), _row(120, "5")]
        entry = _parse_entry(cells, PAGE_WIDTH)
        assert entry is not None
        assert entry["page"] == ""
        assert entry["title"] == "結論 5"

    def test_dot_leader_cells_are_dropped(self) -> None:
        cells = [_row(72, "摘要"), _row(200, ". . . ."), _row(520, "1")]
        entry = _parse_entry(cells, PAGE_WIDTH)
        assert entry is not None
        assert entry["title"] == "摘要"


class TestJoinWrappedTitle:
    def test_hyphen_at_wrap_is_dehyphenated(self) -> None:
        assert _join_wrapped_title("Exam-", "ple (2024)") == (
            "Example (2024)"
        )

    def test_cjk_fragments_join_without_space(self) -> None:
        assert _join_wrapped_title("第一部分", "測試內容標題") == "第一部分測試內容標題"

    def test_latin_fragments_keep_one_space(self) -> None:
        assert _join_wrapped_title("(Model A + Mod", "data)") == "(Model A + Mod data)"


class TestMergeContinuations:
    def test_wrapped_numbered_entry_absorbs_continuation(self) -> None:
        entries = [
            _entry("2.2", "A Long Example Titl-", page="", level=2),
            _entry("", "e (2024)", page="15", level=1),
        ]
        assert _merge_continuations(entries) == [
            _entry("2.2", "A Long Example Title (2024)", page="15", level=2),
        ]

    def test_numbered_entry_with_page_is_not_a_continuation_target(self) -> None:
        # The previous entry already has its page number, so the next line is a real
        # (number-less) entry, not a wrap tail.
        entries = [
            _entry("2.2", "Method", page="9", level=2),
            _entry("", "摘要", page="i", level=1),
        ]
        assert _merge_continuations(entries) == entries

    def test_unnumbered_front_matter_does_not_absorb_neighbour(self) -> None:
        entries = [
            _entry("", "頁次", page="", level=1),
            _entry("", "摘要", page="i", level=1),
        ]
        assert _merge_continuations(entries) == entries


class TestGroupRows:
    def test_same_baseline_groups_together_sorted_by_x(self) -> None:
        lines = [_row(130, "研究背景", y=100), _row(90, "1.1", y=101)]
        rows = _group_rows(lines)
        assert len(rows) == 1
        assert [c["text"] for c in rows[0]] == ["1.1", "研究背景"]

    def test_different_baselines_are_separate_rows_in_y_order(self) -> None:
        lines = [_row(72, "second", y=200), _row(72, "first", y=100)]
        rows = _group_rows(lines)
        assert [r[0]["text"] for r in rows] == ["first", "second"]


class TestFindHeading:
    def test_exact_title_consumed_siblings_kept(self) -> None:
        lines = [
            _row(72, "目錄", y=50),
            _row(72, "圖目錄", y=100),
            _row(72, "摘要", y=150),
        ]
        heading, remaining, found = _find_heading(lines)
        assert heading == "目錄"
        assert found is True
        # "圖目錄" is a sibling index, not the page title -> stays an entry.
        assert [ln["text"] for ln in remaining] == ["圖目錄", "摘要"]

    def test_continuation_page_without_title_reports_not_found(self) -> None:
        # A multi-page TOC's later page has no "目錄" title line of its own.
        lines = [_row(72, "3.4.7 檢視結果", y=100), _row(72, "3.5 網頁", y=130)]
        heading, remaining, found = _find_heading(lines)
        assert found is False
        assert heading == "目錄"  # defaulted, but caller must not emit it
        assert len(remaining) == len(lines)  # nothing consumed as a title


class TestReconstructTocMarkdown:
    """Full orchestration with text extraction stubbed (blank PDF for open())."""

    @pytest.fixture
    def blank_pdf(self, tmp_path: object) -> str:
        path = f"{tmp_path}/blank.pdf"
        doc = pymupdf.open()
        doc.new_page()
        doc.save(path)
        doc.close()
        return path

    def _stub_lines(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(
            reconstructor,
            "_extract_lines",
            lambda _page: [dict(ln) for ln in _TOC_LINES],
        )

    def test_nested_list_with_title_no_page_numbers(
        self,
        monkeypatch: pytest.MonkeyPatch,
        blank_pdf: str,
    ) -> None:
        self._stub_lines(monkeypatch)
        result = reconstruct_toc_markdown(blank_pdf, include_page_numbers=False)
        assert result == (
            "## 目錄\n\n- 摘要\n- 一、緒論\n  - 1.1 研究背景\n"
        )

    def test_include_page_numbers(
        self,
        monkeypatch: pytest.MonkeyPatch,
        blank_pdf: str,
    ) -> None:
        self._stub_lines(monkeypatch)
        result = reconstruct_toc_markdown(blank_pdf, include_page_numbers=True)
        assert result == (
            "## 目錄\n\n- 摘要 … i\n- 一、緒論 … 1\n  - 1.1 研究背景 … 2\n"
        )

    def test_exclude_title(
        self,
        monkeypatch: pytest.MonkeyPatch,
        blank_pdf: str,
    ) -> None:
        self._stub_lines(monkeypatch)
        result = reconstruct_toc_markdown(
            blank_pdf,
            include_page_numbers=False,
            include_title=False,
        )
        assert result == "- 摘要\n- 一、緒論\n  - 1.1 研究背景\n"

    def test_continuation_page_omits_duplicate_title(
        self,
        monkeypatch: pytest.MonkeyPatch,
        blank_pdf: str,
    ) -> None:
        # A multi-page TOC's later page has no 目錄 title line; it must NOT get a
        # "## 目錄" heading, or the whole-document output shows a duplicate title.
        continuation = [
            {"x0": 90, "x1": 120, "y": 120, "text": "3.4.7"},
            {"x0": 130, "x1": 250, "y": 120, "text": "檢視結果"},
            {"x0": 72, "x1": 120, "y": 150, "text": "3.5"},
            {"x0": 130, "x1": 250, "y": 150, "text": "系統架構"},
            {"x0": 72, "x1": 120, "y": 180, "text": "3.6"},
            {"x0": 130, "x1": 250, "y": 180, "text": "技術選型"},
        ]
        monkeypatch.setattr(
            reconstructor,
            "_extract_lines",
            lambda _page: [dict(ln) for ln in continuation],
        )
        result = reconstruct_toc_markdown(blank_pdf, include_page_numbers=False)
        assert result == (
            "    - 3.4.7 檢視結果\n  - 3.5 系統架構\n  - 3.6 技術選型\n"
        )

    def test_wrapped_entry_is_merged_end_to_end(
        self,
        monkeypatch: pytest.MonkeyPatch,
        blank_pdf: str,
    ) -> None:
        # "2.2 A Long Example Titl-" wraps: its page (and "e (2024)" tail) land on
        # the next, number-less line, which must fold back into 2.2 rather than
        # becoming a stray top-level bullet.
        wrapped = [
            {"x0": 72, "x1": 100, "y": 100, "text": "2.1"},
            {"x0": 110, "x1": 250, "y": 100, "text": "Intro"},
            {"x0": 520, "x1": 530, "y": 100, "text": "5"},
            {"x0": 72, "x1": 100, "y": 130, "text": "2.2"},
            {"x0": 110, "x1": 400, "y": 130, "text": "A Long Example Titl-"},
            {"x0": 110, "x1": 250, "y": 160, "text": "e (2024)"},
            {"x0": 520, "x1": 530, "y": 160, "text": "15"},
            {"x0": 72, "x1": 100, "y": 190, "text": "2.3"},
            {"x0": 110, "x1": 250, "y": 190, "text": "Done"},
            {"x0": 520, "x1": 530, "y": 190, "text": "20"},
        ]
        monkeypatch.setattr(
            reconstructor,
            "_extract_lines",
            lambda _page: [dict(ln) for ln in wrapped],
        )
        result = reconstruct_toc_markdown(blank_pdf, include_page_numbers=False)
        assert result == (
            "  - 2.1 Intro\n  - 2.2 A Long Example Title (2024)\n  - 2.3 Done\n"
        )

    def test_page_index_out_of_range_returns_none(self, blank_pdf: str) -> None:
        assert reconstruct_toc_markdown(blank_pdf, page_index=99) is None

    def test_too_few_entries_returns_none(
        self,
        monkeypatch: pytest.MonkeyPatch,
        blank_pdf: str,
    ) -> None:
        monkeypatch.setattr(
            reconstructor,
            "_extract_lines",
            lambda _page: [{"x0": 72, "x1": 120, "y": 120, "text": "摘要"}],
        )
        assert reconstruct_toc_markdown(blank_pdf) is None

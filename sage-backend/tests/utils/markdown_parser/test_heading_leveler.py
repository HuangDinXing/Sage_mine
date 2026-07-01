"""Characterization tests for the font-size heading releveler.

Covers three layers without needing a real thesis PDF:
- the pure matching helpers (``_norm`` / ``_add_level`` / ``_match_level``), which
  must match a heading whether or not its section number is attached;
- ``relevel_headings_by_font_size`` stamping logic, with the font oracle stubbed
  so the rewrite/gating rules are tested deterministically;
- ``_multipage_font_levels`` against a tiny synthetic multi-page PDF, to lock the
  "font size that recurs across pages = a heading level" ranking.
"""

import pymupdf
import pytest

from utils.markdown_parser.steps import headings
from utils.markdown_parser.steps.headings import (
    _add_level,
    _match_level,
    _multipage_font_levels,
    _norm,
    relevel_headings_by_font_size,
)

# Depth a "1.1" / "一、" section maps to in these fixtures (chapter=1, section=2).
_SECTION_LEVEL = 2


class TestMatchingHelpers:
    def test_norm_drops_whitespace_and_emphasis(self) -> None:
        assert _norm("( Web Application )") == _norm("(Web Application)")
        assert _norm("**研究** 背景") == "研究背景"

    def test_match_by_full_text_and_by_title_only(self) -> None:
        levels: dict[str, int] = {}
        _add_level(levels, "1.1 研究背景", _SECTION_LEVEL)
        # Backend merged number+title onto one line.
        assert _match_level(levels, "1.1 研究背景") == _SECTION_LEVEL
        # Oracle saw the bare title (number was on a separate text-layer line).
        assert _match_level(levels, "研究背景") == _SECTION_LEVEL

    def test_cjk_enumerator_is_stripped_for_matching(self) -> None:
        levels: dict[str, int] = {}
        _add_level(levels, "一、緒論", 1)
        assert _match_level(levels, "緒論") == 1

    def test_unknown_heading_returns_none(self) -> None:
        assert _match_level({}, "不存在") is None


class TestRelevelStamping:
    """The stamping logic with the font oracle stubbed (no PDF read)."""

    def _stub_levels(
        self,
        monkeypatch: pytest.MonkeyPatch,
        levels: dict[str, int],
    ) -> None:
        monkeypatch.setattr(
            headings,
            "_font_size_levels",
            lambda _path, _page=None: levels,
        )

    def test_wrong_depth_heading_is_corrected(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        self._stub_levels(monkeypatch, {"研究背景": 3})
        assert relevel_headings_by_font_size("## 研究背景", "x.pdf") == "### 研究背景"

    def test_misdetected_list_item_is_promoted_to_heading(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        self._stub_levels(monkeypatch, {"研究背景": 2})
        assert relevel_headings_by_font_size("- 研究背景", "x.pdf") == "## 研究背景"

    def test_body_paragraph_matching_a_heading_is_not_promoted(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Not already structural (no #/- marker) -> must stay a paragraph even
        # though its text matches a known heading.
        self._stub_levels(monkeypatch, {"研究背景": 1})
        assert relevel_headings_by_font_size("研究背景", "x.pdf") == "研究背景"

    def test_unmatched_heading_is_left_unchanged(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        self._stub_levels(monkeypatch, {"研究背景": 1})
        assert relevel_headings_by_font_size("## 其他標題", "x.pdf") == "## 其他標題"

    def test_no_levels_returns_input_unchanged(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        self._stub_levels(monkeypatch, {})
        text = "## 研究背景\n\nbody"
        assert relevel_headings_by_font_size(text, "x.pdf") == text

    def test_oracle_exception_returns_input_unchanged(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        def boom(_path: str, _page: int | None = None) -> dict[str, int]:
            msg = "oracle failed"
            raise RuntimeError(msg)

        monkeypatch.setattr(headings, "_font_size_levels", boom)
        text = "## 研究背景"
        assert relevel_headings_by_font_size(text, "x.pdf") == text


class TestMultipageFontLevels:
    def test_recurring_large_font_becomes_h1(self, tmp_path: object) -> None:
        # Build a 5-page PDF: a large heading line on every page (recurs across
        # pages) over a body of smaller, higher-character-count text.
        pdf_path = f"{tmp_path}/multi.pdf"
        doc = pymupdf.open()
        for _ in range(5):
            page = doc.new_page()
            page.insert_text((72, 72), "Chapter Heading", fontsize=24)
            page.insert_text((72, 120), "body text " * 30, fontsize=11)
        doc.save(pdf_path)
        doc.close()

        with pymupdf.open(pdf_path) as opened:
            levels = _multipage_font_levels(opened)

        # The 24pt line that appears on all pages is the top heading level.
        assert _match_level(levels, "Chapter Heading") == 1
        # Body text (the most common size) is not a heading.
        assert _match_level(levels, "body text") is None

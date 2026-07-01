"""Characterization tests for collapse_cjk_wrap_spaces.

marker joins a CJK word wrapped across a line break with a space (so a word split
as two physical lines comes back as "文 字"); we drop a lone space sitting
between two CJK characters, while leaving spaces that touch Latin or digits, and
any deliberate 2+ space run, untouched.
"""

from utils.markdown_parser.steps.cjk import collapse_cjk_wrap_spaces


class TestCollapseCjkWrapSpaces:
    def test_space_between_two_ideographs_is_removed(self) -> None:
        assert collapse_cjk_wrap_spaces("文 字") == "文字"
        assert collapse_cjk_wrap_spaces("測試內 容資料") == "測試內容資料"

    def test_double_space_between_ideographs_is_kept(self) -> None:
        # A wrap join is always a single space, so a 2-space run between two CJK
        # characters is deliberate (e.g. alignment padding), NOT a wrap -- keep it.
        assert collapse_cjk_wrap_spaces("項目  說明") == "項目  說明"

    def test_space_after_cjk_punctuation_is_removed(self) -> None:
        # 、 is CJK punctuation; a wrap right after it leaves a stray space.
        assert collapse_cjk_wrap_spaces("甲、 乙") == "甲、乙"

    def test_space_between_cjk_and_latin_is_kept(self) -> None:
        assert collapse_cjk_wrap_spaces("Test 中文字") == "Test 中文字"
        assert collapse_cjk_wrap_spaces("中文字 Test") == "中文字 Test"

    def test_space_between_cjk_and_digit_is_kept(self) -> None:
        assert collapse_cjk_wrap_spaces("表 4.3") == "表 4.3"

    def test_cjk_then_spaces_then_latin_is_kept(self) -> None:
        # CJK followed by spaces then Latin: spaces touch Latin, so they stay.
        assert collapse_cjk_wrap_spaces("標題  Sample") == "標題  Sample"

    def test_pure_latin_is_untouched(self) -> None:
        assert collapse_cjk_wrap_spaces("a b  c") == "a b  c"

    def test_newline_between_ideographs_is_not_touched(self) -> None:
        # Only spaces/tabs are collapsed; a real line boundary is preserved.
        assert collapse_cjk_wrap_spaces("文\n字") == "文\n字"

from agents.tools.retrieval.check_punctuation import (
    _EMPTY_THESIS_MSG,
    _NO_VIOLATIONS_MSG,
    _check_punctuation_impl,
)

# =============================================================================
# Tests
# =============================================================================


class TestCheckPunctuationImpl:
    def test_empty_content_returns_empty_message(self) -> None:
        assert _check_punctuation_impl("") == _EMPTY_THESIS_MSG

    def test_consistent_style_after_code_block_stripping(self) -> None:
        content = (
            "```\n"             # 1
            "( ( ( ( (\n"        # 2 (would trigger brackets-mixed without stripping)
            "```\n"              # 3
            "\n"                 # 4
            "real（only） full\n"  # 5
        )

        assert _check_punctuation_impl(content) == _NO_VIOLATIONS_MSG

    def test_brackets_mixed_flags_minority_full_width(self) -> None:
        content = "use(this) and(that) but（other）\n"

        expected = (
            'brackets-mixed: 2 half-width "()", 1 full-width "（）"; '
            "showing 1 of 1 full-width\n"
            "  1: use(this) and(that) but（other）"
        )
        assert _check_punctuation_impl(content) == expected

    def test_bracket_spacing_flags_no_space_minority(self) -> None:
        content = "abc (def) ghi (jkl) mno(pqr)\n"

        expected = (
            "bracket-spacing: 2 with leading space, 1 without; "
            "showing 1 of 1 no-space\n"
            "  1: abc (def) ghi (jkl) mno(pqr)"
        )
        assert _check_punctuation_impl(content) == expected

    def test_sentence_punct_orders_examples_by_source_position(self) -> None:
        content = (
            "中文,然後\n"      # 1: half_after_cjk
            "abc。\n"           # 2: full_after_ascii
            "更多中文,然後\n"  # 3: half_after_cjk
            "xyz。\n"           # 4: full_after_ascii
            "最後中文,然後\n"  # 5: half_after_cjk
        )

        expected = (
            "sentence-punct: 5 mixed-style sentence punctuations; "
            "showing 3\n"
            "  1: 中文,然後\n"
            "  2: abc。\n"
            "  3: 更多中文,然後"
        )
        assert _check_punctuation_impl(content) == expected

    def test_quotes_mixed_flags_smart_minority_on_tie(self) -> None:
        content = "中文「引用」 “smart” quotes\n"

        expected = (
            'quotes-mixed: 2 CJK「」, 2 smart " "; '
            "showing 1 of 2 smart\n"
            "  1: 中文「引用」 “smart” quotes"
        )
        assert _check_punctuation_impl(content) == expected

    def test_cjk_ascii_spacing_flags_minority(self) -> None:
        content = "中文 abc 漢字def\n"

        expected = (
            "cjk-ascii-spacing: 2 with space, 1 without; "
            "showing 1 of 1 no-space\n"
            "  1: 中文 abc 漢字def"
        )
        assert _check_punctuation_impl(content) == expected

    def test_multiple_violations_separated_by_blank_lines(self) -> None:
        content = (
            "abc(x) and （y） here\n"        # 1: brackets-mixed (1 vs 1, tie → full minority)
            "中文 abc 漢字def\n"   # 2: cjk-ascii-spacing
        )

        expected = (
            'brackets-mixed: 1 half-width "()", 1 full-width "（）"; '
            "showing 1 of 1 full-width\n"
            "  1: abc(x) and （y） here"
            "\n\n"
            "cjk-ascii-spacing: 2 with space, 1 without; "
            "showing 1 of 1 no-space\n"
            "  2: 中文 abc 漢字def"
        )
        assert _check_punctuation_impl(content) == expected

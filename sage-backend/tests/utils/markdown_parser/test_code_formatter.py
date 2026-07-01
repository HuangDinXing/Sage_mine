"""Characterization tests for the code/prompt cleanup filters.

``unwrap_promoted_code_headings`` undoes a literal "# X" prompt line that marker
promoted to a heading ("## # X"); ``strip_continuation_arrows`` drops the margin
line-wrap arrows (U+21AA) the thesis listing leaks into the text.
"""

from utils.markdown_parser.steps.code import (
    strip_continuation_arrows,
    unwrap_promoted_code_headings,
)

ARROW = chr(0x21AA)


class TestUnwrapPromotedCodeHeadings:
    def test_promoted_hash_line_is_unwrapped(self) -> None:
        assert unwrap_promoted_code_headings("## # Section") == "# Section"
        assert (
            unwrap_promoted_code_headings("###### # Note")
            == "# Note"
        )

    def test_real_heading_is_kept(self) -> None:
        assert unwrap_promoted_code_headings("## Introduction") == "## Introduction"
        assert unwrap_promoted_code_headings("### A.1 Sample") == "### A.1 Sample"

    def test_only_the_promoted_line_changes(self) -> None:
        md = "# 附錄\n\n## # Section\n\nbody"
        assert unwrap_promoted_code_headings(md) == "# 附錄\n\n# Section\n\nbody"


class TestStripContinuationArrows:
    def test_trailing_arrow_is_removed(self) -> None:
        assert strip_continuation_arrows(f"compile a {ARROW}") == "compile a"

    def test_inline_arrow_keeps_bullet_and_text(self) -> None:
        result = strip_continuation_arrows(f"- {ARROW} number, line range)")
        assert result == "- number, line range)"

    def test_standalone_arrow_line_is_dropped(self) -> None:
        assert strip_continuation_arrows(f"a\n{ARROW}\nb") == "a\nb"

    def test_bulleted_empty_arrow_line_is_dropped(self) -> None:
        assert strip_continuation_arrows(f"x\n- {ARROW}\ny") == "x\ny"

    def test_text_without_arrow_is_untouched(self) -> None:
        text = "no arrow here\nsecond line"
        assert strip_continuation_arrows(text) == text

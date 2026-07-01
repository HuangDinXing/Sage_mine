"""Characterization tests for restore_ordered_lists.

A bullet stacked on a line that already carries its own marker (``- 1. x`` or a
``- [1] ...`` reference entry) has the injected bullet stripped; section numbers
like ``3.1`` (no space after the first dot), task lists, links, and plain bullets
are left untouched.
"""

from utils.markdown_parser.steps.lists import restore_ordered_lists


class TestRestoreOrderedLists:
    def test_dash_number_dot_becomes_ordered(self) -> None:
        assert restore_ordered_lists("- 1. 第一項") == "1. 第一項"

    def test_star_number_paren_becomes_ordered(self) -> None:
        assert restore_ordered_lists("* 2) item") == "2) item"

    def test_leading_indent_is_preserved(self) -> None:
        assert restore_ordered_lists("    - 3. nested") == "    3. nested"

    def test_bracketed_reference_marker_is_unbulleted(self) -> None:
        line = '- [1] A. Author et al., "A sample title," 2024.'
        assert restore_ordered_lists(line) == '[1] A. Author et al., "A sample title," 2024.'

    def test_multi_digit_reference_marker(self) -> None:
        assert restore_ordered_lists("- [12] Example Corp.") == "[12] Example Corp."

    def test_task_list_checkbox_is_not_touched(self) -> None:
        # "[ ]" / "[x]" wrap non-digits, so a task list stays a bullet list.
        assert restore_ordered_lists("- [ ] todo") == "- [ ] todo"
        assert restore_ordered_lists("- [x] done") == "- [x] done"

    def test_bulleted_link_is_not_touched(self) -> None:
        assert restore_ordered_lists("- [text](url)") == "- [text](url)"

    def test_dotted_section_number_is_not_touched(self) -> None:
        # "3.1" has no space after the first dot, so it must not be mistaken for
        # an ordered-list marker; left for the heading pass.
        assert restore_ordered_lists("- 3.1 研究背景") == "- 3.1 研究背景"

    def test_plain_bullet_is_unchanged(self) -> None:
        assert restore_ordered_lists("- apple") == "- apple"

    def test_already_ordered_line_is_unchanged(self) -> None:
        assert restore_ordered_lists("1. already ordered") == "1. already ordered"

    def test_mixed_block_only_affects_matching_lines(self) -> None:
        text = "- 1. first\n- plain\n  - 2. second\n- 3.2 section"
        expected = "1. first\n- plain\n  2. second\n- 3.2 section"
        assert restore_ordered_lists(text) == expected

import importlib

import pytest

from agents.tools.markdown.grep import (
    _EMPTY_PATTERN_MSG,
    _MAX_LINE_CHARS,
    _MAX_RESULTS,
    _NO_MATCH_TEMPLATE,
    _TRUNCATED_TEMPLATE,
    _grep_impl,
)

# =============================================================================
# Test Constants
# =============================================================================

# The package __init__ re-exports the `grep` tool object under the module's
# name, so resolve the actual module for monkeypatching.
grep_module = importlib.import_module("agents.tools.markdown.grep")

OVER_LIMIT_MATCHES = _MAX_RESULTS + 1
EXPECTED_TWO_MATCHES = 2
SMALL_OUTPUT_CAP = 200


# =============================================================================
# Tests
# =============================================================================


class TestGrepImpl:
    def test_empty_pattern_returns_guard_message(self) -> None:
        result = _grep_impl("anything", pattern="", case_sensitive=True)

        assert result == _EMPTY_PATTERN_MSG

    def test_no_match_returns_template_with_pattern(self) -> None:
        result = _grep_impl(
            "hello world\nsecond line",
            pattern="absent",
            case_sensitive=True,
        )

        assert result == _NO_MATCH_TEMPLATE.format(pattern="absent")

    def test_multiple_matches_with_one_based_line_numbers(self) -> None:
        content = "alpha\nbeta foo\ngamma\nfoo bar\n"

        result = _grep_impl(content, pattern="foo", case_sensitive=True)

        lines = result.split("\n")
        assert len(lines) == EXPECTED_TWO_MATCHES
        assert lines[0] == "2: beta foo"
        assert lines[1] == "4: foo bar"

    def test_case_sensitivity_default_and_disabled_preserves_original_case(
        self,
    ) -> None:
        content = "abc line\nABC LINE\n"

        sensitive = _grep_impl(content, pattern="ABC", case_sensitive=True)

        assert "1:" not in sensitive
        assert "2: ABC LINE" in sensitive

        insensitive = _grep_impl(content, pattern="ABC", case_sensitive=False)

        assert "1: abc line" in insensitive
        assert "2: ABC LINE" in insensitive

    def test_truncation_reports_total_and_shown(self) -> None:
        content = "\n".join(f"hit {i}" for i in range(OVER_LIMIT_MATCHES))

        result = _grep_impl(content, pattern="hit", case_sensitive=True)

        expected_body = "\n".join(f"{i + 1}: hit {i}" for i in range(_MAX_RESULTS))
        expected = _TRUNCATED_TEMPLATE.format(
            body=expected_body,
            total=OVER_LIMIT_MATCHES,
            shown=_MAX_RESULTS,
        )
        assert result == expected

    def test_regex_class_covers_token_family_in_one_call(self) -> None:
        content = "text [1] here\nplain prose\nsee [15] and [2]\ncites (2024) style\n"

        result = _grep_impl(content, pattern=r"\[\d+\]", case_sensitive=True)

        assert "1: text [1] here" in result
        assert "3: see [15] and [2]" in result
        assert "plain prose" not in result
        assert "(2024)" not in result

    def test_escaped_metacharacters_match_literally(self) -> None:
        content = "paragraph here\naxb only\na.b literally\n"

        result = _grep_impl(content, pattern=r"a\.b", case_sensitive=True)

        assert result.split("\n") == ["3: a.b literally"]

    def test_invalid_regex_returns_guidance_instead_of_raising(self) -> None:
        result = _grep_impl("anything", pattern="[15", case_sensitive=True)

        assert result.startswith("Error: invalid regex")
        assert "[15" in result
        assert "Escape" in result

    def test_context_lines_marks_matches_and_separates_blocks(self) -> None:
        content = "l1\nmatch A\nl3\nl4\nl5\nl6\nmatch B\nl8"

        result = _grep_impl(
            content,
            pattern="match",
            case_sensitive=True,
            context_lines=1,
        )

        assert result == (
            "1- l1\n2: match A\n3- l3\n--\n6- l6\n7: match B\n8- l8"
        )

    def test_context_windows_merge_when_overlapping(self) -> None:
        content = "l1\nmatch A\nl3\nmatch B\nl5"

        result = _grep_impl(
            content,
            pattern="match",
            case_sensitive=True,
            context_lines=1,
        )

        assert result == "1- l1\n2: match A\n3- l3\n4: match B\n5- l5"

    def test_output_char_cap_truncates_and_guides(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(grep_module, "_MAX_OUTPUT_CHARS", SMALL_OUTPUT_CAP)
        content = "\n".join(f"hit number {i}" for i in range(30))

        result = _grep_impl(content, pattern="hit", case_sensitive=True)

        assert f"output truncated at {SMALL_OUTPUT_CAP} characters" in result
        assert "30 matches" in result
        # Body is cut at a line boundary within the cap; only the guidance
        # message may extend past it.
        body = result.rsplit("\n(", 1)[0]
        assert len(body) <= SMALL_OUTPUT_CAP

    def test_long_matched_line_is_clipped_around_the_match(self) -> None:
        content = "x" * 300 + " TARGET " + "y" * 300

        result = _grep_impl(content, pattern="TARGET", case_sensitive=True)

        assert "TARGET" in result
        assert result.startswith("1: …")
        assert result.endswith("…")
        assert len(result) <= len("1: ") + _MAX_LINE_CHARS + 2

    def test_long_context_line_is_clipped_from_the_head(self) -> None:
        content = "c" * 400 + "\nmatch here"

        result = _grep_impl(
            content,
            pattern="match",
            case_sensitive=True,
            context_lines=1,
        )

        context_line = result.split("\n")[0]
        assert context_line.startswith("1- c")
        assert context_line.endswith("…")
        assert len(context_line) <= len("1- ") + _MAX_LINE_CHARS + 2

    def test_context_window_clamps_at_document_edges(self) -> None:
        content = "match first\nl2\nl3\nmatch last"

        result = _grep_impl(
            content,
            pattern="match",
            case_sensitive=True,
            context_lines=2,
        )

        assert result == "1: match first\n2- l2\n3- l3\n4: match last"

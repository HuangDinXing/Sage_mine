from agents.tools.retrieval.grep import (
    _EMPTY_PATTERN_MSG,
    _MAX_RESULTS,
    _grep_impl,
)

# =============================================================================
# Test Constants
# =============================================================================

OVER_LIMIT_MATCHES = _MAX_RESULTS + 1
EXPECTED_TWO_MATCHES = 2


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

        assert "'absent'" in result
        assert "does not prove" in result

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

        body, footer = result.rsplit("\n", 1)
        assert footer == f"({OVER_LIMIT_MATCHES} matches; showing first {_MAX_RESULTS})"

        body_lines = body.split("\n")
        assert len(body_lines) == _MAX_RESULTS
        assert body_lines[0] == "1: hit 0"
        assert body_lines[-1] == f"{_MAX_RESULTS}: hit {_MAX_RESULTS - 1}"

    def test_literal_substring_semantics_not_regex(self) -> None:
        content = "paragraph here\naxb only\na.b literally\n"

        substring = _grep_impl(content, pattern="graph", case_sensitive=True)

        assert "1: paragraph here" in substring

        literal_dot = _grep_impl(content, pattern="a.b", case_sensitive=True)

        assert literal_dot.split("\n") == ["3: a.b literally"]

from agents.tools.retrieval.read_lines import (
    _ERR_RANGE_OUT_OF_BOUNDS,
    _ERR_START_AFTER_END,
    _ERR_TOO_MANY_CHARS,
    _ERR_TOO_MANY_LINES,
    MAX_CHARS,
    MAX_LINES,
    _read_lines_impl,
)

# =============================================================================
# Test Constants
# =============================================================================

OVER_LIMIT_LINES = MAX_LINES + 1
WIDE_LINE_WIDTH = MAX_CHARS // 10  # 10 lines x wide width > MAX_CHARS
WIDE_LINE_COUNT = 10
EXPECTED_THREE_LINES = 3
EXPECTED_ONE_LINE = 1


# =============================================================================
# Tests
# =============================================================================


class TestReadLinesImpl:
    def test_start_after_end_returns_guard_message(self) -> None:
        result = _read_lines_impl("a\nb\nc\n", start_line=10, end_line=5)

        assert result == _ERR_START_AFTER_END.format(start=10, end=5)

    def test_fully_out_of_bounds_returns_error(self) -> None:
        content = "line1\nline2\nline3\nline4\nline5\n"

        result = _read_lines_impl(content, start_line=10, end_line=20)

        assert result == _ERR_RANGE_OUT_OF_BOUNDS.format(start=10, end=20, total=5)

    def test_partial_out_of_bounds_clamps_silently(self) -> None:
        content = "line1\nline2\nline3\nline4\nline5\n"

        result = _read_lines_impl(content, start_line=-2, end_line=3)

        assert not result.startswith("Error:")
        lines = result.split("\n")
        assert len(lines) == EXPECTED_THREE_LINES
        assert lines[0] == "1: line1"
        assert lines[1] == "2: line2"
        assert lines[2] == "3: line3"

    def test_exceeds_max_lines_returns_error_with_navigation_hint(self) -> None:
        content = "\n".join(f"line{i}" for i in range(OVER_LIMIT_LINES))

        result = _read_lines_impl(content, start_line=1, end_line=OVER_LIMIT_LINES)

        assert result == _ERR_TOO_MANY_LINES.format(
            requested=OVER_LIMIT_LINES,
            limit=MAX_LINES,
        )

    def test_exceeds_max_chars_returns_error_with_navigation_hint(self) -> None:
        wide_line = "x" * WIDE_LINE_WIDTH
        content = "\n".join([wide_line] * WIDE_LINE_COUNT)

        formatted = "\n".join(
            f"{i}: {wide_line}" for i in range(1, WIDE_LINE_COUNT + 1)
        )
        result = _read_lines_impl(content, start_line=1, end_line=WIDE_LINE_COUNT)

        assert result == _ERR_TOO_MANY_CHARS.format(
            chars=len(formatted),
            limit=MAX_CHARS,
        )

    def test_normal_range_returns_lines_with_one_based_numbers(self) -> None:
        content = "alpha\nbeta\ngamma\ndelta\nepsilon\n"

        result = _read_lines_impl(content, start_line=2, end_line=4)

        assert result == "2: beta\n3: gamma\n4: delta"

    def test_single_line_range_returns_single_line(self) -> None:
        content = "alpha\nbeta\ngamma\n"

        result = _read_lines_impl(content, start_line=2, end_line=2)

        lines = result.split("\n")
        assert len(lines) == EXPECTED_ONE_LINE
        assert lines[0] == "2: beta"

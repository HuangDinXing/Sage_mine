import bisect


def build_line_starts(content: str) -> list[int]:
    """Build a list of character positions where each line starts.

    This function pre-computes line boundaries for efficient line number lookup
    using binary search. It handles all line ending types consistently.

    Args:
        content: The full text content.

    Returns:
        List of character positions where each line starts (0-indexed positions).
        The first element is always 0 (start of content).
    """
    lines = content.splitlines()
    line_starts = [0]
    pos = 0
    for line in lines:
        pos += len(line) + 1  # +1 for newline character
        line_starts.append(pos)
    return line_starts


def get_line_number(line_starts: list[int], char_pos: int) -> int:
    """Get 1-based line number for a character position using binary search.

    Args:
        line_starts: Pre-computed list of line start positions.
        char_pos: Character position (0-based) in the content.

    Returns:
        The 1-based line number.
    """
    return bisect.bisect_right(line_starts, char_pos)

"""Compact the pipe tables the backends emit.

Both backends pad every cell to its column width and stretch the delimiter row to
match (``|---------------------|``), which renders identically to a short table
but bloats the raw Markdown. We rewrite each table row with single-space cell
padding and a fixed ``---`` delimiter per column. Cells never contain a literal
``|`` (marker drops it, docling escapes it to ``&#124;``), so splitting on ``|``
is safe; ``<br>`` inside a cell is preserved.
"""

from __future__ import annotations

import re

_DELIMITER_ROW = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)+\|?\s*$")
_MIN_PIPES = 2


def _is_table_row(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and stripped.count("|") >= _MIN_PIPES


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def compact_tables(markdown: str) -> str:
    out: list[str] = []
    for line in markdown.split("\n"):
        if not _is_table_row(line):
            out.append(line)
        elif _DELIMITER_ROW.match(line):
            out.append("| " + " | ".join("---" for _ in _cells(line)) + " |")
        else:
            out.append("| " + " | ".join(_cells(line)) + " |")
    return "\n".join(out)

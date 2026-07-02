"""Flatten MinerU's raw HTML tables into GFM pipe tables.

MinerU emits ``<table>`` HTML because pipe tables cannot express merged cells,
but nothing downstream reads HTML: the agent's table tools tokenise GFM pipe
tables only, and the frontend's react-markdown drops raw HTML for XSS safety.
Flattening is lossy by design — a ``rowspan`` value is repeated on every row it
spans (fill-down), a ``colspan`` value lands in its first column and the rest
stay empty. Literal ``|`` in cell text becomes ``&#124;`` — the same convention
docling uses — because ``compact_tables`` runs next and splits rows on ``|``
without honouring backslash escapes, so ``\\|`` would be torn apart there.

Pluggable: only the MinerU backends slot this into ``build_steps``'s
``pre_table_steps``; unplug it there once downstream consumers grow HTML
support. Malformed table markup is left untouched rather than half-converted.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser

_TABLE_BLOCK = re.compile(r"<table\b.*?</table>", re.IGNORECASE | re.DOTALL)
_WS = re.compile(r"\s+")


def _span_attr(attrs: dict[str, str | None], name: str) -> int:
    try:
        return max(1, int(attrs.get(name) or 1))
    except ValueError:
        return 1


class _TableGrid(HTMLParser):
    """Collect one ``<table>`` into a dense grid, expanding row/col spans."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        # (row, col) -> value pre-claimed by a rowspan on an earlier row.
        self._claimed: dict[tuple[int, int], str] = {}
        self._row = -1
        self._col = 0
        self._cell: list[str] | None = None
        self._span = (1, 1)

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        if tag == "tr":
            self._row += 1
            self._col = 0
            self.rows.append([])
        elif tag in ("td", "th"):
            attr_map = dict(attrs)
            self._span = (
                _span_attr(attr_map, "rowspan"),
                _span_attr(attr_map, "colspan"),
            )
            self._cell = []
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cell is not None:
            self._commit_cell("".join(self._cell))
            self._cell = None
        elif tag == "tr" and self._row >= 0:
            self._drain_claimed()

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def _drain_claimed(self) -> None:
        """Append cells this row inherited from rowspans in earlier rows."""
        while (self._row, self._col) in self._claimed:
            self.rows[self._row].append(self._claimed.pop((self._row, self._col)))
            self._col += 1

    def _commit_cell(self, text: str) -> None:
        self._drain_claimed()
        value = _WS.sub(" ", text).strip().replace("|", "&#124;")
        rowspan, colspan = self._span
        for col_offset in range(colspan):
            cell_value = value if col_offset == 0 else ""
            self.rows[self._row].append(cell_value)
            for row_offset in range(1, rowspan):
                claim = (self._row + row_offset, self._col + col_offset)
                self._claimed[claim] = cell_value
        self._col += colspan


def _grid_to_pipe(rows: list[list[str]]) -> str | None:
    rows = [row for row in rows if any(cell for cell in row)]
    if not rows:
        return None
    width = max(len(row) for row in rows)
    padded = [row + [""] * (width - len(row)) for row in rows]
    header, *body = padded
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in range(width)) + " |",
    ]
    lines += ["| " + " | ".join(row) + " |" for row in body]
    return "\n".join(lines)


def flatten_html_tables(markdown: str) -> str:
    def replace(match: re.Match[str]) -> str:
        grid = _TableGrid()
        grid.feed(match.group(0))
        grid.close()
        pipe = _grid_to_pipe(grid.rows)
        return pipe if pipe is not None else match.group(0)

    return _TABLE_BLOCK.sub(replace, markdown)

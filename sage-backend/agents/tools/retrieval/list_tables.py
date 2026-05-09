from typing import Any

import mistune
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from .helpers import build_line_starts, get_line_number

THESIS_TABLE_SEARCH_DESC = """\
Returns every table in the thesis as the complete, final enumeration.

If the response reports no tables, the thesis contains no tables. \
Do not use `grep` to re-verify the absence.\
"""


def _extract_text(children: list[Any]) -> str:
    parts: list[str] = []

    for child in children:
        if child.get("type") == "text":
            parts.append(child.get("raw", ""))
        elif child.get("children"):
            parts.append(_extract_text(child["children"]))

    return "".join(parts)


def _header_cells(table: dict[str, Any]) -> list[str]:
    head = next(
        (c for c in table.get("children", []) if c.get("type") == "table_head"),
        None,
    )

    if head is None:
        return []

    return [
        _extract_text(cell.get("children", [])).strip()
        for cell in head.get("children", [])
        if cell.get("type") == "table_cell"
    ]


def _body_row_count(table: dict[str, Any]) -> int:
    body = next(
        (c for c in table.get("children", []) if c.get("type") == "table_body"),
        None,
    )

    if body is None:
        return 0

    return sum(1 for c in body.get("children", []) if c.get("type") == "table_row")


def _locate_table(
    table: dict[str, Any],
    content: str,
    line_starts: list[int],
    search_from: int,
) -> tuple[tuple[int, int], int] | None:
    """Return ((start_line, end_line), next_search_pos) for ``table``, or None."""
    cells = _header_cells(table)

    if not cells or not cells[0]:
        return None

    first_cell = cells[0]
    pos = search_from

    while True:
        idx = content.find(first_cell, pos)

        if idx == -1:
            return None

        line_start = content.rfind("\n", 0, idx) + 1
        line_end = content.find("\n", idx)

        if line_end == -1:
            line_end = len(content)

        line = content[line_start:line_end]

        if line.lstrip().startswith("|") and all(c in line for c in cells if c):
            start_line = get_line_number(line_starts, line_start)
            end_line = start_line + 1 + _body_row_count(table)
            return (start_line, end_line), line_end

        pos = idx + len(first_cell)


def _enumerate_tables(content: str) -> list[tuple[int, int]]:
    markdown = mistune.create_markdown(renderer=None, plugins=["table"])

    tokens, _ = markdown.parse(content)

    if isinstance(tokens, str):
        return []

    line_starts = build_line_starts(content)

    tables: list[tuple[int, int]] = []
    cursor = 0
    for token in tokens:
        if token.get("type") != "table":
            continue
        located = _locate_table(token, content, line_starts, cursor)
        if located is None:
            continue
        span, cursor = located
        tables.append(span)
    return tables


@tool(description=THESIS_TABLE_SEARCH_DESC)
async def list_tables(
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None

    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""
    tables = _enumerate_tables(content) if content.strip() else []

    if not tables:
        return (
            "No tables found in thesis. "
            "This is the complete enumeration; do not grep to re-verify."
        )

    content_lines = content.splitlines()
    out: list[str] = []
    for s, e in tables:
        header = content_lines[s - 1].strip() if 0 < s <= len(content_lines) else ""
        out.append(f"{s}-{e}: {header}")
    return "\n".join(out)

from dataclasses import dataclass
from typing import Any

import mistune
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._line_tracking import line_tracking

THESIS_TABLE_SEARCH_DESC = """\
Returns every table and its line range in the thesis, as the complete, final enumeration.

If the response reports no tables, the thesis contains no tables. Do not use `grep` to re-verify the absence.\
"""

_NO_TABLES_MSG = (
    "No tables found in thesis. "
    "This is the complete enumeration; do not grep to re-verify."
)

_TABLE_LINE_TEMPLATE = "{span}: {header}"


@dataclass
class Table:
    line_number: int
    end_line: int
    header_text: str


def _body_row_count(table: dict[str, Any]) -> int:
    body = next(
        (c for c in table.get("children", []) if c.get("type") == "table_body"),
        None,
    )

    if body is None:
        return 0

    return sum(1 for c in body.get("children", []) if c.get("type") == "table_row")


def _extract_tables(content: str) -> list[Table]:
    if not content:
        return []

    markdown = mistune.create_markdown(
        renderer=None,
        plugins=["table", line_tracking],
    )
    tokens, _ = markdown.parse(content)

    if isinstance(tokens, str):
        return []

    lines = content.splitlines()
    items: list[Table] = []

    for token in tokens:
        if token.get("type") != "table" or "_line" not in token:
            continue

        line_no: int = token["_line"]
        end_line = line_no + 1 + _body_row_count(token)
        items.append(
            Table(
                line_number=line_no,
                end_line=end_line,
                header_text=lines[line_no - 1],
            ),
        )

    return items


def _list_tables_impl(content: str) -> str:
    items = _extract_tables(content)

    if not items:
        return _NO_TABLES_MSG

    return "\n".join(
        _TABLE_LINE_TEMPLATE.format(
            span=f"{item.line_number}-{item.end_line}",
            header=item.header_text,
        )
        for item in items
    )


@tool(description=THESIS_TABLE_SEARCH_DESC)
async def list_tables(
    runtime: ToolRuntime[AgentContext],
) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return _list_tables_impl(thesis.content or "")

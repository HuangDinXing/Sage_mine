import asyncio
from pathlib import Path

import pymupdf
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._pdf import get_thesis_pdf_path

SEARCH_PDF_TEXT_DESC = """\
Searches the PDF text layer for literal phrases and returns each match's page number and bounding box. This is the bridge from Markdown findings to PDF pages: locate content in the Markdown (`grep`, `list_tables`, ...), then search a distinctive phrase from it here to learn which page it sits on, and inspect that page with `screenshot_page` or `read_page_layout`.

Pass every phrase you need in ONE call (e.g. all table captions at once); do not search one phrase per turn. Matching is case-insensitive and tolerates line wraps. Short or common phrases match many places; prefer a distinctive phrase of a few words (e.g. a caption or heading).\
"""

_MIN_QUERY_CHARS = 2
_MAX_QUERIES = 50
_MAX_MATCHES_PER_QUERY = 20

_QUERY_LINE_TMPL = "'{query}': {matches}"
_MATCH_TMPL = "p{page} bbox=({x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f})"
_TRUNCATED_TMPL = "... (+more, truncated at {limit}; use a more distinctive phrase)"
_NO_MATCH_MSG = "no matches"
_QUERY_TOO_SHORT_MSG = "skipped (query must be at least {limit} characters)"
_NO_MATCH_FOOTER = (
    "Note: a phrase with no matches may cross a page break or differ from the "
    "Markdown rendering (e.g. full-width vs half-width punctuation); retry it "
    "with a shorter or different fragment."
)
_ERR_NO_QUERIES = "Error: queries must contain at least one phrase."
_ERR_TOO_MANY_QUERIES = "Error: {count} queries exceeds limit of {limit} per call."
_LOAD_FAILED_TMPL = "Error: failed to search PDF text: {error}"


class SearchPdfTextArgs(BaseModel):
    queries: list[str] = Field(
        ...,
        description=(
            "Literal phrases to locate; batch every phrase you need in one call"
        ),
    )


def _format_matches(matches: list[tuple[int, pymupdf.Rect]], *, truncated: bool) -> str:
    if not matches:
        return _NO_MATCH_MSG
    rendered = "; ".join(
        _MATCH_TMPL.format(page=page, x0=r.x0, y0=r.y0, x1=r.x1, y1=r.y1)
        for page, r in matches
    )
    if truncated:
        rendered += " " + _TRUNCATED_TMPL.format(limit=_MAX_MATCHES_PER_QUERY)
    return rendered


def _search_pdf_text_impl(pdf_path: str | Path, queries: list[str]) -> str:
    stripped = [q.strip() for q in queries]
    if not stripped:
        return _ERR_NO_QUERIES
    if len(stripped) > _MAX_QUERIES:
        return _ERR_TOO_MANY_QUERIES.format(count=len(stripped), limit=_MAX_QUERIES)

    results: dict[str, list[tuple[int, pymupdf.Rect]]] = {q: [] for q in stripped}
    with pymupdf.open(pdf_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            for query, matches in results.items():
                if len(query) < _MIN_QUERY_CHARS:
                    continue
                if len(matches) > _MAX_MATCHES_PER_QUERY:
                    continue
                matches.extend(
                    (page_number, rect) for rect in page.search_for(query)
                )

    lines = []
    any_no_match = False
    for query in stripped:
        if len(query) < _MIN_QUERY_CHARS:
            rendered = _QUERY_TOO_SHORT_MSG.format(limit=_MIN_QUERY_CHARS)
        else:
            matches = results[query]
            truncated = len(matches) > _MAX_MATCHES_PER_QUERY
            rendered = _format_matches(
                matches[:_MAX_MATCHES_PER_QUERY],
                truncated=truncated,
            )
            any_no_match = any_no_match or not matches
        lines.append(_QUERY_LINE_TMPL.format(query=query, matches=rendered))

    if any_no_match:
        lines.append(_NO_MATCH_FOOTER)
    return "\n".join(lines)


@tool(description=SEARCH_PDF_TEXT_DESC, args_schema=SearchPdfTextArgs)
async def search_pdf_text(
    queries: list[str],
    runtime: ToolRuntime[AgentContext],
) -> str:
    try:
        assert runtime.store is not None
        thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
        pdf_path = get_thesis_pdf_path(thesis)

        return await asyncio.to_thread(_search_pdf_text_impl, pdf_path, queries)
    except Exception as e:
        return _LOAD_FAILED_TMPL.format(error=e)

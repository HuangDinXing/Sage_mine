"""Correct Markdown heading levels from font size (see CONVERSION_ISSUES.md).

The layout models cluster on font size but their levels are unstable, so we use
pymupdf4llm as a level *oracle* (body = most common size; larger sizes -> H1..H6)
and stamp those levels onto the backend's own headings by matching text (whitespace
and emphasis stripped). Only lines the backend already made heading/list are
rewritten; unmatched lines stay. Needs a body-text baseline, so a headings-only
page is degenerate.
"""

from __future__ import annotations

import re
from collections import defaultdict

import pymupdf
import pymupdf4llm  # type: ignore[import-untyped]
import structlog

logger = structlog.get_logger()

_HEADING_LINE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
# Strip a leading heading / list marker to expose the line's own text.
_LEADING_MARKER = re.compile(r"^\s*(?:#{1,6}\s+|[-*]\s+)")
# Characters dropped before comparing two renderings of the same heading.
_NOISE = re.compile(r"[\s*_`]+")
# A leading section enumerator ("3.4.1", "一、") stripped so a heading matches
# whether or not its number is attached: in some PDFs the number and title sit on
# separate text-layer lines (oracle sees them apart) while the backend merges them.
_ENUMERATOR = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?|[一二三四五六七八九十百]+、?)\s*")
# Max Markdown heading depth.
_MAX_LEVEL = 6
# A genuine heading style recurs across pages; one-off display fonts (a cover
# title, a crest caption) appear on a page or two. Require a heading font size to
# span at least this many pages (scaled up a little for long documents) before we
# treat it as a heading level — this keeps front-matter fonts from stealing H1.
_MIN_HEADING_PAGES = 4
_PAGES_PER_LEVEL_STEP = 20


def _norm(text: str) -> str:
    """Whitespace/emphasis-insensitive key for matching the same heading text."""
    return _NOISE.sub("", text)


def _add_level(levels: dict[str, int], text: str, level: int) -> None:
    """Register a heading's level under both its full text and its title-only key."""
    levels.setdefault(_norm(text), level)
    title = _norm(_ENUMERATOR.sub("", text))
    if title:
        levels.setdefault(title, level)


def _match_level(levels: dict[str, int], text: str) -> int | None:
    """Look up a heading's level by full text, then by title with the number stripped."""
    level = levels.get(_norm(text))
    if level is not None:
        return level
    title = _norm(_ENUMERATOR.sub("", text))
    return levels.get(title) if title else None


def _multipage_font_levels(doc: pymupdf.Document) -> dict[str, int]:
    # Rank only font sizes that recur across pages, so front-matter's one-off large
    # fonts don't steal the top levels. Body = size with the most characters.
    size_chars: dict[int, int] = defaultdict(int)
    pages_of_size: dict[int, set[int]] = defaultdict(set)
    records: list[tuple[str, int]] = []
    for page_no in range(doc.page_count):
        blocks = doc[page_no].get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]
        for block in blocks:
            for line in block.get("lines", []):
                spans = line["spans"]
                text = "".join(span["text"] for span in spans).strip()
                if not text:
                    continue
                size = round(max(span["size"] for span in spans))
                size_chars[size] += len(text)
                pages_of_size[size].add(page_no)
                records.append((text, size))

    if not size_chars:
        return {}

    body_size = max(size_chars, key=lambda s: size_chars[s])
    min_pages = max(_MIN_HEADING_PAGES, doc.page_count // _PAGES_PER_LEVEL_STEP)
    heading_sizes = sorted(
        (
            size
            for size in size_chars
            if size > body_size and len(pages_of_size[size]) >= min_pages
        ),
        reverse=True,
    )[:_MAX_LEVEL]
    level_of = {size: level for level, size in enumerate(heading_sizes, start=1)}

    levels: dict[str, int] = {}
    for text, size in records:
        level = level_of.get(size)
        if level is not None:
            _add_level(levels, text, level)
    return levels


def _singlepage_font_levels(doc: pymupdf.Document, page_index: int) -> dict[str, int]:
    levels: dict[str, int] = {}
    headers = pymupdf4llm.IdentifyHeaders(doc, max_levels=_MAX_LEVEL)
    md = pymupdf4llm.to_markdown(
        doc,
        pages=[page_index],
        hdr_info=headers,
        show_progress=False,
    )
    for line in md.split("\n"):
        match = _HEADING_LINE.match(line.strip())
        if match:
            levels[_norm(match.group(2))] = len(match.group(1))

    # If the smallest emitted level > 1, a bigger font tier was eaten by a non-
    # heading (e.g. a watermark) and pushed everything down; shift back so top = H1.
    if levels:
        offset = min(levels.values()) - 1
        if offset > 0:
            levels = {text: level - offset for text, level in levels.items()}
    return levels


def _font_size_levels(pdf_path: str, page_index: int | None) -> dict[str, int]:
    """Map heading text -> level; page_index=None ranks the whole doc, an int a single page."""
    with pymupdf.open(pdf_path) as doc:
        if page_index is not None and page_index >= doc.page_count:
            return {}
        if page_index is None and doc.page_count > 1:
            return _multipage_font_levels(doc)
        return _singlepage_font_levels(doc, page_index or 0)


def relevel_headings_by_font_size(
    markdown: str,
    pdf_path: str,
    page_index: int | None = None,
) -> str:
    """Rewrite heading/list lines to their font-size level; unmatched lines (and, on failure, all) stay."""
    try:
        levels = _font_size_levels(pdf_path, page_index)
    except Exception as exc:  # never let heading polish break a conversion
        logger.warning("heading_relevel_failed", error=str(exc))
        return markdown

    if not levels:
        return markdown

    out: list[str] = []
    for line in markdown.split("\n"):
        stripped = line.strip()
        text = _LEADING_MARKER.sub("", stripped)
        level = _match_level(levels, text) if text else None
        # Only touch lines the backend already made structural — never promote a paragraph.
        is_structural = bool(re.match(r"^(#{1,6}\s+|[-*]\s+)", stripped))
        if level is not None and is_structural:
            out.append(f"{'#' * level} {text}")
        else:
            out.append(line)
    return "\n".join(out)

import asyncio
from collections import Counter
from pathlib import Path

import pymupdf
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis

from ._layout import POINTS_PER_CM, BlockLayout, parse_text_blocks
from ._pdf import get_thesis_pdf_path

GET_PAGE_GEOMETRY_DESC = """\
Returns per-page geometry for a page range: page size, text-area margins, and column count, plus the median margins and the pages deviating from them. Ranges wider than 20 pages return a compact report: pages matching the dominant size and column count with all margins near the median are grouped into one line; every other page is listed individually, tagged with what deviates. Request 20 pages or fewer for full per-page values.

Use this to shortlist suspicious pages before `screenshot_page` or `read_page_layout`. It is the authoritative source for margin and page-size rules.\
"""

_MAX_SPAN = 500
_DETAIL_SPAN = 20
_DEVIATION_THRESHOLD_PT = 14.0  # ~0.5 cm
_MAX_DEVIATION_ENTRIES = 30
_MIN_BLOCKS_FOR_COLUMNS = 4
_MIN_BLOCKS_PER_COLUMN = 2
_SPANNING_BLOCK_RATIO = 0.2
_MIN_PAGES_FOR_MEDIAN = 2

_HEADER = (
    "Margins in pt (1 cm = 28.35 pt; 1 inch = 72 pt), measured to the "
    "outermost text (headers/footers/page numbers included)."
)
_PAGE_LINE_TMPL = (
    "p{page}: {width:.0f}x{height:.0f}pt "
    "T={top:.0f} B={bottom:.0f} L={left:.0f} R={right:.0f}pt cols={cols}"
)
_NO_TEXT_LINE_TMPL = "p{page}: {width:.0f}x{height:.0f}pt (no extractable text)"
_MEDIAN_LINE_TMPL = (
    "Median margins: T={top:.0f} B={bottom:.0f} L={left:.0f} R={right:.0f}pt "
    "(T={top_cm:.2f} B={bottom_cm:.2f} L={left_cm:.2f} R={right_cm:.2f}cm)"
)
_CONFORMING_LINE_TMPL = (
    "{pages}: {size} cols={cols}, all margins within {threshold:.0f}pt of "
    "median ({count} page(s))"
)
_MORE_DEVIATING_TMPL = (
    "(+{count} more deviating page(s); narrow the range for detail)"
)
_DEVIATION_LINE_TMPL = (
    "Pages deviating >{threshold:.0f}pt ({threshold_cm:.1f}cm) from median: {pages}"
)
_NO_DEVIATION_MSG = (
    "Pages deviating >{threshold:.0f}pt ({threshold_cm:.1f}cm) from median: none"
)
_ERR_RANGE_TMPL = (
    "Error: invalid page range [{start}, {end}]; "
    "must satisfy 1 <= start <= end <= {total}."
)
_ERR_SPAN_TMPL = "Error: range spans {span} pages, exceeding limit of {limit}."
_LOAD_FAILED_TMPL = "Error: failed to read page geometry: {error}"


class GetPageGeometryArgs(BaseModel):
    start_page: int = Field(default=1, description="1-based inclusive start page")
    end_page: int | None = Field(
        default=None,
        description="1-based inclusive end page; defaults to the last page",
    )


def _estimate_columns(
    blocks: list[BlockLayout],
    body: tuple[float, float, float, float],
) -> int:
    if len(blocks) < _MIN_BLOCKS_FOR_COLUMNS:
        return 1
    mid = (body[0] + body[2]) / 2
    left = sum(1 for b in blocks if b.bbox[2] < mid)
    right = sum(1 for b in blocks if b.bbox[0] > mid)
    spanning = len(blocks) - left - right
    if (
        left >= _MIN_BLOCKS_PER_COLUMN
        and right >= _MIN_BLOCKS_PER_COLUMN
        and spanning <= len(blocks) * _SPANNING_BLOCK_RATIO
    ):
        return 2
    return 1


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def _compress_page_ranges(pages: list[int]) -> str:
    """Render sorted page numbers as compact ranges, e.g. 'p1-5, p7, p9-12'."""
    segments: list[str] = []
    start = prev = pages[0]
    for page in pages[1:]:
        if page == prev + 1:
            prev = page
            continue
        segments.append(f"p{start}" if start == prev else f"p{start}-{prev}")
        start = prev = page
    segments.append(f"p{start}" if start == prev else f"p{start}-{prev}")
    return ", ".join(segments)


def _render_deviation_summary(
    margins: dict[int, tuple[float, float, float, float]],
    medians: tuple[float, ...],
) -> str:
    side_labels = ("T", "B", "L", "R")
    deviations = []
    for page_number, page_margins in margins.items():
        sides = [
            side_labels[side]
            for side in range(4)
            if abs(page_margins[side] - medians[side]) > _DEVIATION_THRESHOLD_PT
        ]
        if sides:
            deviations.append(f"p{page_number} ({','.join(sides)})")
    if not deviations:
        return _NO_DEVIATION_MSG.format(
            threshold=_DEVIATION_THRESHOLD_PT,
            threshold_cm=_DEVIATION_THRESHOLD_PT / POINTS_PER_CM,
        )
    shown = deviations[:_MAX_DEVIATION_ENTRIES]
    if len(deviations) > _MAX_DEVIATION_ENTRIES:
        shown.append(f"+{len(deviations) - _MAX_DEVIATION_ENTRIES} more")
    return _DEVIATION_LINE_TMPL.format(
        threshold=_DEVIATION_THRESHOLD_PT,
        threshold_cm=_DEVIATION_THRESHOLD_PT / POINTS_PER_CM,
        pages=", ".join(shown),
    )


def _render_compact_lines(
    margins: dict[int, tuple[float, float, float, float]],
    sizes: dict[int, str],
    columns: dict[int, int],
    page_lines: dict[int, str],
    medians: tuple[float, ...],
) -> list[str]:
    """Group conforming pages into ranges; tag each deviating page's cause."""
    modal_size = Counter(sizes.values()).most_common(1)[0][0]
    modal_cols = Counter(columns.values()).most_common(1)[0][0]
    conforming = [
        p
        for p, m in margins.items()
        if sizes[p] == modal_size
        and columns[p] == modal_cols
        and all(
            abs(m[side] - medians[side]) <= _DEVIATION_THRESHOLD_PT
            for side in range(4)
        )
    ]
    deviating = [p for p in margins if p not in set(conforming)]

    lines: list[str] = []
    if conforming:
        lines.append(
            _CONFORMING_LINE_TMPL.format(
                pages=_compress_page_ranges(conforming),
                size=modal_size,
                cols=modal_cols,
                threshold=_DEVIATION_THRESHOLD_PT,
                count=len(conforming),
            ),
        )
    side_labels = ("T", "B", "L", "R")
    for p in deviating[:_MAX_DEVIATION_ENTRIES]:
        reasons = []
        if sizes[p] != modal_size:
            reasons.append("size")
        if columns[p] != modal_cols:
            reasons.append("cols")
        reasons += [
            side_labels[side]
            for side in range(4)
            if abs(margins[p][side] - medians[side]) > _DEVIATION_THRESHOLD_PT
        ]
        lines.append(f"{page_lines[p]} ({','.join(reasons)})")
    if len(deviating) > _MAX_DEVIATION_ENTRIES:
        lines.append(
            _MORE_DEVIATING_TMPL.format(
                count=len(deviating) - _MAX_DEVIATION_ENTRIES,
            ),
        )
    return lines


def _get_page_geometry_impl(
    pdf_path: str | Path,
    start_page: int,
    end_page: int | None,
) -> str:
    with pymupdf.open(pdf_path) as doc:
        total = doc.page_count
        resolved_end = total if end_page is None else end_page
        if start_page < 1 or resolved_end > total or start_page > resolved_end:
            return _ERR_RANGE_TMPL.format(
                start=start_page,
                end=resolved_end,
                total=total,
            )
        span = resolved_end - start_page + 1
        if span > _MAX_SPAN:
            return _ERR_SPAN_TMPL.format(span=span, limit=_MAX_SPAN)

        # page -> (top, bottom, left, right)
        margins: dict[int, tuple[float, float, float, float]] = {}
        page_lines: dict[int, str] = {}
        no_text_lines: dict[int, str] = {}
        sizes: dict[int, str] = {}
        columns: dict[int, int] = {}
        for page_number in range(start_page, resolved_end + 1):
            page = doc[page_number - 1]
            width, height = page.rect.width, page.rect.height
            blocks = parse_text_blocks(page, preview_chars=0)
            if not blocks:
                no_text_lines[page_number] = _NO_TEXT_LINE_TMPL.format(
                    page=page_number,
                    width=width,
                    height=height,
                )
                continue

            body = (
                min(b.bbox[0] for b in blocks),
                min(b.bbox[1] for b in blocks),
                max(b.bbox[2] for b in blocks),
                max(b.bbox[3] for b in blocks),
            )
            page_margins = (body[1], height - body[3], body[0], width - body[2])
            margins[page_number] = page_margins
            sizes[page_number] = f"{width:.0f}x{height:.0f}pt"
            columns[page_number] = _estimate_columns(blocks, body)
            page_lines[page_number] = _PAGE_LINE_TMPL.format(
                page=page_number,
                width=width,
                height=height,
                top=page_margins[0],
                bottom=page_margins[1],
                left=page_margins[2],
                right=page_margins[3],
                cols=columns[page_number],
            )

        lines = [_HEADER]
        all_pages = sorted([*page_lines, *no_text_lines])

        if len(margins) < _MIN_PAGES_FOR_MEDIAN:
            lines += [
                page_lines[p] if p in page_lines else no_text_lines[p]
                for p in all_pages
            ]
            return "\n".join(lines)

        medians = tuple(
            _median([m[side] for m in margins.values()]) for side in range(4)
        )
        median_line = _MEDIAN_LINE_TMPL.format(
            top=medians[0],
            bottom=medians[1],
            left=medians[2],
            right=medians[3],
            top_cm=medians[0] / POINTS_PER_CM,
            bottom_cm=medians[1] / POINTS_PER_CM,
            left_cm=medians[2] / POINTS_PER_CM,
            right_cm=medians[3] / POINTS_PER_CM,
        )

        if span <= _DETAIL_SPAN:
            lines += [
                page_lines[p] if p in page_lines else no_text_lines[p]
                for p in all_pages
            ]
            lines.append(median_line)
            lines.append(_render_deviation_summary(margins, medians))
            return "\n".join(lines)

        lines += _render_compact_lines(margins, sizes, columns, page_lines, medians)
        lines += [no_text_lines[p] for p in sorted(no_text_lines)]
        lines.append(median_line)
        return "\n".join(lines)


@tool(description=GET_PAGE_GEOMETRY_DESC, args_schema=GetPageGeometryArgs)
async def get_page_geometry(
    runtime: ToolRuntime[AgentContext],
    start_page: int = 1,
    end_page: int | None = None,
) -> str:
    try:
        assert runtime.store is not None
        thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
        pdf_path = get_thesis_pdf_path(thesis)

        return await asyncio.to_thread(
            _get_page_geometry_impl,
            pdf_path,
            start_page,
            end_page,
        )
    except Exception as e:
        return _LOAD_FAILED_TMPL.format(error=e)

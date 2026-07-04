"""Shared text-block parsing for the PDF layout tools.

Block indices assigned here are the common addressing scheme across tools:
`read_page_layout` reports blocks as b0, b1, ... and
`screenshot_page(annotate=True)` draws the same indices onto the rendered
page, so numeric findings and visual findings can reference each other.
"""

from dataclasses import dataclass, field
from itertools import pairwise
from statistics import median
from typing import Any

import pymupdf

from ._pdf import TEXT_BLOCK_TYPE

POINTS_PER_CM = 28.3465


@dataclass
class BlockLayout:
    index: int
    bbox: tuple[float, float, float, float]
    font_summary: list[str] = field(default_factory=list)
    line_count: int = 0
    median_line_gap: float | None = None
    text_preview: str = ""


def _block_bbox(raw: dict[str, Any]) -> tuple[float, float, float, float]:
    bbox = raw.get("bbox", (0.0, 0.0, 0.0, 0.0))
    return (float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3]))


def parse_text_blocks(
    page: pymupdf.Page,
    preview_chars: int = 60,
) -> list[BlockLayout]:
    blocks: list[BlockLayout] = []
    text_dict = page.get_text("dict")

    for raw in text_dict.get("blocks", []):
        if raw.get("type") != TEXT_BLOCK_TYPE:
            continue

        fonts: set[str] = set()
        text_parts: list[str] = []
        line_tops: list[float] = []
        for line in raw.get("lines", []):
            line_bbox = line.get("bbox")
            if line_bbox:
                line_tops.append(float(line_bbox[1]))
            for span in line.get("spans", []):
                if span.get("text"):
                    text_parts.append(span["text"])
                font = span.get("font", "Unknown")
                size = round(float(span.get("size", 0.0)), 1)
                fonts.add(f"{font} ({size}pt)")

        if not text_parts:
            continue

        joined = " ".join(text_parts).strip()
        preview = (
            joined
            if len(joined) <= preview_chars
            else joined[:preview_chars] + "..."
        )
        # Top-to-top distance between consecutive lines approximates the
        # baseline-to-baseline leading the formatting rules talk about.
        gaps = [b - a for a, b in pairwise(line_tops) if b > a]

        blocks.append(
            BlockLayout(
                index=len(blocks),
                bbox=_block_bbox(raw),
                font_summary=sorted(fonts),
                line_count=len(line_tops),
                median_line_gap=round(median(gaps), 1) if gaps else None,
                text_preview=preview,
            ),
        )

    return blocks

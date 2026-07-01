"""Assemble each backend's post-processing pipeline (see CONVERSION_ISSUES.md).

Both backends thread their rendered markdown through the same ordered tail —
relevel headings first, then clean lists/links/CJK, compact tables, and restore
the TOC last. Centralising that order here is the single source of truth for the
ordering invariants, so the two backends can't drift apart.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from utils.markdown_parser.steps.cjk import collapse_cjk_wrap_spaces
from utils.markdown_parser.steps.headings import relevel_headings_by_font_size
from utils.markdown_parser.steps.links import repair_wrapped_links, unwrap_url_links
from utils.markdown_parser.steps.lists import restore_ordered_lists
from utils.markdown_parser.steps.tables import compact_tables
from utils.markdown_parser.toc.context import restore_toc_blocks

if TYPE_CHECKING:
    from collections.abc import Sequence

    from utils.markdown_parser.pipeline import MarkdownStep


def build_steps(
    *,
    pdf_path: str | None,
    toc_blocks: dict[str, str],
    strip_redundant_toc_heading: bool = False,
    pre_table_steps: Sequence[MarkdownStep] = (),
) -> list[MarkdownStep]:
    """Ordered post-processing steps shared by both backends.

    ``pdf_path=None`` skips the font-size releveler (DOCX has no PDF to read).
    ``pre_table_steps`` are backend-specific filters slotted in just before table
    compaction (marker's code-listing cleanup). ``restore_toc_blocks`` always runs
    last, or the passes above would promote TOC entries to headings.
    """
    steps: list[MarkdownStep] = []
    if pdf_path is not None:
        steps.append(partial(relevel_headings_by_font_size, pdf_path=pdf_path))
    steps += [
        restore_ordered_lists,
        unwrap_url_links,
        repair_wrapped_links,
        collapse_cjk_wrap_spaces,
        *pre_table_steps,
        compact_tables,
        partial(
            restore_toc_blocks,
            blocks=toc_blocks,
            strip_redundant_heading=strip_redundant_toc_heading,
        ),
    ]
    return steps

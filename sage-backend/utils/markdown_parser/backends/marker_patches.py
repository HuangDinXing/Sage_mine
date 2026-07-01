"""Import-time monkeypatches for marker / markdownify (see CONVERSION_ISSUES.md).

Import for side effects before a marker conversion. Kept apart from the parser so
the parser reads as the parser, not a pile of third-party hacks.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import ftfy
import marker.builders.ocr as _marker_ocr_builder
import marker.processors.table as _marker_table_processor
import marker.providers.pdf as _marker_pdf_provider
from marker.renderers.markdown import Markdownify
from marker.schema.blocks import TableOfContents

from utils.markdown_parser.toc.context import stash_toc_placeholder

if TYPE_CHECKING:
    from marker.schema.document import Document

_orig_fix_text = ftfy.fix_text


def _fix_text_keep_fullwidth(
    text: str,
    config: ftfy.TextFixerConfig | None = None,
    **kwargs: Any,
) -> str:
    kwargs.pop("fix_character_width", None)
    base = config if config is not None else ftfy.TextFixerConfig()
    return _orig_fix_text(text, config=base._replace(fix_character_width=False), **kwargs)


# fix_character_width folds full-width CJK punctuation to half-width. Each marker
# module holds its own `from ftfy import fix_text`, so patch each that touches
# document text — equation stays (it wants ASCII math, not CJK punctuation).
for _marker_module in (_marker_pdf_provider, _marker_ocr_builder, _marker_table_processor):
    _marker_module.fix_text = _fix_text_keep_fullwidth


def _unwrap_tag(self: Markdownify, el: object, text: str, parent_tags: object) -> str:  # noqa: ARG001
    return text


# Flatten sup/sub/bold (unreliable for CJK); italic is kept — IEEE refs rely on it.
Markdownify.convert_sup = _unwrap_tag
Markdownify.convert_sub = _unwrap_tag
Markdownify.convert_b = _unwrap_tag
Markdownify.convert_strong = _unwrap_tag

_orig_md_escape = Markdownify.escape


def _escape_keep_underscores_asterisks(
    self: Markdownify,
    text: str,
    *args: Any,
    **kwargs: Any,
) -> str:
    saved_ast = self.options.get("escape_asterisks")
    saved_us = self.options.get("escape_underscores")
    self.options["escape_asterisks"] = False
    self.options["escape_underscores"] = False
    try:
        escaped: str = _orig_md_escape(self, text, *args, **kwargs)
    finally:
        self.options["escape_asterisks"] = saved_ast
        self.options["escape_underscores"] = saved_us
    return escaped


# Keep literal _ / * : they appear in DOIs and prompt-template vars, not emphasis.
Markdownify.escape = _escape_keep_underscores_asterisks

_orig_toc_assemble_html = TableOfContents.assemble_html


def _toc_aware_assemble_html(
    self: TableOfContents,
    document: Document,
    child_blocks: Any,
    parent_structure: Any = None,
    block_config: dict[str, Any] | None = None,
) -> str:
    page_index = self.page_id if self.page_id is not None else 0
    token = stash_toc_placeholder(page_index, include_title=True)
    if token is not None:
        return f"<p>{token}</p>"
    fallback: str = _orig_toc_assemble_html(
        self,
        document,
        child_blocks,
        parent_structure,
        block_config,
    )
    return fallback


# Per-block replacement, not a whole-doc short-circuit (that dropped every non-TOC page).
TableOfContents.assemble_html = _toc_aware_assemble_html

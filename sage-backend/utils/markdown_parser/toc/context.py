"""Shared text-layer TOC reconstruction for both backends (see CONVERSION_ISSUES.md).

A backend's TOC-region serializer hook calls ``stash_toc_placeholder`` to swap the
region for an inert token and stash a text-layer rebuild; ``restore_toc_blocks``
swaps it back at the end of the pipeline. The hook runs deep in the backend
renderer with no way to pass arguments, so per-conversion state rides a
thread-local that ``toc_reconstruction`` sets up around the render call.
"""

from __future__ import annotations

import re
import threading
from contextlib import contextmanager
from typing import TYPE_CHECKING

import structlog

from utils.markdown_parser.toc.reconstructor import reconstruct_toc_markdown

if TYPE_CHECKING:
    from collections.abc import Iterator

logger = structlog.get_logger()

# Must survive markdown/HTML escaping and match no heading text.
_TOC_PLACEHOLDER = "TOCPLACEHOLDER"

_context = threading.local()


@contextmanager
def toc_reconstruction(
    pdf_path: str | None,
    *,
    mode: str,
    file_name: str,
) -> Iterator[dict[str, str]]:
    """Yields the stash dict; ``pdf_path=None`` disables reconstruction (e.g. DOCX)."""
    _context.pdf_path = pdf_path
    blocks: dict[str, str] = {}
    _context.blocks = blocks
    try:
        yield blocks
    finally:
        _context.pdf_path = None
        _context.blocks = None
        if blocks:
            logger.info(
                "toc_reconstructed_from_text_layer",
                file_name=file_name,
                mode=mode,
                toc_pages=len(blocks),
            )


def stash_toc_placeholder(page_index: int, *, include_title: bool) -> str | None:
    """Stash a rebuilt TOC, return its placeholder token, or None to fall back."""
    pdf_path = getattr(_context, "pdf_path", None)
    blocks = getattr(_context, "blocks", None)
    if not pdf_path or blocks is None:
        return None
    toc_markdown = reconstruct_toc_markdown(
        pdf_path,
        page_index=page_index,
        include_page_numbers=False,
        include_title=include_title,
    )
    if toc_markdown is None:
        return None
    token = f"{_TOC_PLACEHOLDER}{len(blocks)}"
    blocks[token] = toc_markdown
    return token


def restore_toc_blocks(
    content: str,
    blocks: dict[str, str],
    *,
    strip_redundant_heading: bool = False,
) -> str:
    """Swap each placeholder token back for its rebuilt list (run after heading/list passes)."""
    # Longest token first: "TOCPLACEHOLDER1" is a prefix of "TOCPLACEHOLDER10", so a
    # naive in-order replace would corrupt higher-indexed tokens (>= 11 TOC pages).
    for token, toc_markdown in sorted(
        blocks.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    ):
        if strip_redundant_heading:
            content = _strip_redundant_toc_heading(content, token, toc_markdown)
        content = content.replace(token, toc_markdown)
    return content


def _strip_redundant_toc_heading(content: str, token: str, toc_markdown: str) -> str:
    # marker also segments the TOC page title into a heading, duplicating the
    # rebuild's own "## 目錄" right before the token; drop marker's.
    stripped = toc_markdown.lstrip()
    if not stripped.startswith("#"):
        return content
    title = stripped.splitlines()[0].lstrip("#").strip()
    if not title:
        return content
    pattern = re.compile(
        rf"(?m)^#{{1,6}}[ \t]*{re.escape(title)}[ \t]*\n(?:[ \t]*\n)*(?={re.escape(token)})",
    )
    return pattern.sub("", content)

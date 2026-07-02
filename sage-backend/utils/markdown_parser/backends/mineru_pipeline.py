"""MinerU ``pipeline`` backend: modular CV pipeline over the text layer.

Continues the weak-hardware / text-layer / no-LLM route (like marker): runs on
CPU, a small GPU only speeds it up. OmniDocBench v1.6 ~86.5 (marker: 78.44).
"""

from __future__ import annotations

from typing import Any

from utils.markdown_parser.backends.mineru_common import MineruMarkdownParser


class MineruPipelineMarkdownParser(MineruMarkdownParser):
    mode = "mineru-pipeline"

    def _do_parse_options(self) -> dict[str, Any]:
        return {
            "backend": "pipeline",
            # Text layer only (marker's disable_ocr equivalent): our inputs
            # always have one, and re-OCR degrades CJK punctuation/numerals.
            # "auto" would silently switch garbled-text-layer PDFs to OCR.
            "parse_method": "txt",
        }

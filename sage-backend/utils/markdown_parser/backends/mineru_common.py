"""Shared MinerU rendering flow for the pipeline and VLM backends.

Both converters call MinerU's ``do_parse`` into a temp directory, read back the
markdown + extracted images, re-home the images through ``FileUtil`` and thread
the text through the shared post-processing tail (``assembly.build_steps``).
Subclasses only choose the MinerU backend via ``_do_parse_options``.
"""

from __future__ import annotations

import json
import re
import tempfile
from abc import abstractmethod
from pathlib import Path
from typing import Any

import structlog

from utils.file_util import FileUtil
from utils.markdown_parser.assembly import build_steps
from utils.markdown_parser.base import (
    ImageAsset,
    MarkdownParser,
    ParsingError,
    RenderResult,
    cleanup_files_on_failure,
    escape_image_alt,
)
from utils.markdown_parser.steps.html_tables import flatten_html_tables

logger = structlog.get_logger()

# MinerU names its per-document output folder after the input stem; a fixed
# ASCII stem sidesteps CJK filenames and MinerU's stem normalisation.
_TASK_STEM = "document"

# MinerU emits pictures as empty-alt links into its images/ dir; match any alt
# to stay robust across versions.
_IMAGE_LINK = re.compile(r"!\[[^\]]*\]\((images/[^)]+)\)")


def _load_captions(md_dir: Path) -> dict[str, str]:
    """Map image path (as referenced in the markdown) -> caption text.

    MinerU's content list carries each figure/table block's caption alongside
    its ``img_path``; the markdown itself only has empty-alt links.
    """
    content_list_path = md_dir / f"{_TASK_STEM}_content_list.json"
    try:
        entries = json.loads(content_list_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.warning(
            "mineru_content_list_unreadable",
            path=str(content_list_path),
        )
        return {}

    captions: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        img_path = entry.get("img_path")
        parts = entry.get("image_caption") or entry.get("table_caption") or []
        caption = " ".join(part.strip() for part in parts).strip()
        if img_path and caption:
            captions[img_path] = caption
    return captions


class MineruMarkdownParser(MarkdownParser):
    """Template for both MinerU converters; subclasses pick the backend."""

    # OCR language hint, pipeline backend only ("ch" covers Traditional
    # Chinese / English mixed text); VLM and hybrid backends ignore it.
    # "ch_server" (medium rec model) was benchmarked and rejected: 7.6x
    # slower on CPU for a net-zero quality delta on our samples (MINERU.md §5).
    _LANG = "ch"

    @abstractmethod
    def _do_parse_options(self) -> dict[str, Any]:
        """Backend-specific ``do_parse`` kwargs (backend, parse_method, ...)."""

    def _render(self, file_path: Path) -> RenderResult:
        with tempfile.TemporaryDirectory(prefix="mineru_") as tmp_dir:
            md_dir = self._run_mineru(file_path, Path(tmp_dir))
            content = (md_dir / f"{_TASK_STEM}.md").read_text(encoding="utf-8")
            captions = _load_captions(md_dir)
            content, images = self._save_images(content, md_dir, captions)

        steps = build_steps(
            pdf_path=str(file_path),
            # MinerU has no TOC serializer hook (unlike marker/docling), so
            # nothing gets stashed; TOC pages render as MinerU emits them.
            toc_blocks={},
            # MinerU emits tables as raw HTML, which neither the agent tools
            # nor the frontend renderer can read; flatten to pipe tables.
            pre_table_steps=(flatten_html_tables,),
        )
        return RenderResult(content=content, images=images, steps=steps)

    def _run_mineru(self, file_path: Path, output_dir: Path) -> Path:
        """Run ``do_parse`` and return the directory holding the markdown."""
        # Heavy import chain (torch/transformers/onnxruntime); deferred so app
        # startup doesn't pay for it before the first MinerU conversion.
        from mineru.cli.common import do_parse, read_fn  # noqa: PLC0415

        do_parse(
            output_dir=str(output_dir),
            pdf_file_names=[_TASK_STEM],
            pdf_bytes_list=[read_fn(file_path)],
            p_lang_list=[self._LANG],
            f_draw_layout_bbox=False,
            f_draw_span_bbox=False,
            f_dump_middle_json=False,
            f_dump_model_output=False,
            f_dump_orig_pdf=False,
            f_dump_content_list=True,
            **self._do_parse_options(),
        )

        # do_parse writes to <output>/<stem>/<subdir>/ where <subdir> depends
        # on backend and method (txt / vlm / hybrid_auto ...); glob instead of
        # reimplementing that naming.
        md_files = sorted(output_dir.glob(f"{_TASK_STEM}/*/{_TASK_STEM}.md"))
        if not md_files:
            msg = f"MinerU produced no markdown output for {file_path.name!r}"
            raise ParsingError(msg)
        return md_files[0].parent

    def _save_images(
        self,
        content: str,
        md_dir: Path,
        captions: dict[str, str],
    ) -> tuple[str, list[ImageAsset]]:
        """Re-home MinerU's extracted images and rewrite their markdown links."""
        images: list[ImageAsset] = []
        replacements: dict[str, str] = {}

        def replace(match: re.Match[str]) -> str:
            rel_path = match.group(1)
            if rel_path not in replacements:
                try:
                    img_data = (md_dir / rel_path).read_bytes()
                except OSError:
                    logger.warning(
                        "mineru_image_missing",
                        image_path=rel_path,
                        mode=self.mode,
                    )
                    return match.group(0)
                caption = captions.get(rel_path) or f"圖{len(images) + 1}"
                absolute_path, url = FileUtil.save_image_file(
                    img_data,
                    Path(rel_path).name,
                )
                images.append(ImageAsset(alt=caption, url=url, path=absolute_path))
                replacements[rel_path] = f"![{escape_image_alt(caption)}]({url})"
            return replacements[rel_path]

        with cleanup_files_on_failure(images):
            content = _IMAGE_LINK.sub(replace, content)

        return content, images

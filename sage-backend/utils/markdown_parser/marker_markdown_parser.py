import asyncio
import time
from io import BytesIO
from pathlib import Path
from typing import Any

import ftfy
import marker.providers.pdf as _marker_pdf_provider
import structlog
from marker.config.parser import ConfigParser
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
from marker.output import text_from_rendered
from marker.processors.reference import ReferenceProcessor
from marker.renderers.markdown import Markdownify

from utils.file_util import FileUtil
from utils.markdown_parser.base import MarkdownParser

logger = structlog.get_logger()

# Marker runs ftfy.fix_text on every span; its default fix_character_width
# rewrites full-width CJK punctuation to half-width. Disable only that fix,
# keep the rest of ftfy's cleanups.
_FTFY_CFG = ftfy.TextFixerConfig(fix_character_width=False)
_marker_pdf_provider.fix_text = lambda s: ftfy.fix_text(s, config=_FTFY_CFG)

# ReferenceProcessor emits positional <span id="page-X-Y"> anchors before blocks
# and turns cross-references into [n](#page-X-Y) links — noise for thesis review.
# Drop it from the default pipeline (passed as string paths, as PdfConverter wants).
_PROCESSORS_WITHOUT_REFERENCE = [
    f"{p.__module__}.{p.__qualname__}"
    for p in PdfConverter.default_processors
    if p is not ReferenceProcessor
]


# Flatten <sup>/<sub>/<b>/<strong> to text: Marker's detection of these is
# unreliable for CJK and the residue is noise, not signal. Italic (<em>/<i>) is
# kept on purpose — IEEE reference formatting relies on it (journal/book names).
def _unwrap_tag(self: Markdownify, el: object, text: str, parent_tags: object) -> str:  # noqa: ARG001
    return text


Markdownify.convert_sup = _unwrap_tag
Markdownify.convert_sub = _unwrap_tag
Markdownify.convert_b = _unwrap_tag
Markdownify.convert_strong = _unwrap_tag


class MarkerMarkdownParser(MarkdownParser):
    async def parse(
        self,
        file_path: Path,
    ) -> tuple[str, list[dict[str, str]]]:
        total_start = time.perf_counter()
        images: list[dict[str, str]] = []

        try:
            content, images = await asyncio.to_thread(
                self._process_with_marker,
                file_path,
            )

            total_time = time.perf_counter() - total_start
            logger.info(
                "document_conversion_completed",
                file_name=file_path.name,
                duration_seconds=round(total_time, 2),
                images_count=len(images),
                content_length=len(content),
                mode="marker",
            )
        except Exception as e:
            total_time = time.perf_counter() - total_start
            logger.exception(
                "document_conversion_failed",
                file_name=file_path.name,
                duration_seconds=round(total_time, 2),
                error=str(e),
                mode="marker",
            )

            if images:
                FileUtil.delete_files([img["file_path"] for img in images])
                images = []

            raise

        return content, images

    def _process_with_marker(
        self,
        file_path: Path,
    ) -> tuple[str, list[dict[str, str]]]:
        marker_config = {
            "output_format": "markdown",
            "timeout": 300,
            "use_llm": False,
            # Drop the PDF's internal \ref/\cite GoTo links; with ReferenceProcessor
            # gone they'd render as dangling [n](#page-X-Y) cross-reference clutter.
            "disable_links": True,
        }
        config_parser = ConfigParser(marker_config)

        converter = PdfConverter(
            config=config_parser.generate_config_dict(),
            artifact_dict=create_model_dict(),
            processor_list=_PROCESSORS_WITHOUT_REFERENCE,
            renderer=config_parser.get_renderer(),
            llm_service=config_parser.get_llm_service(),
        )
        rendered = converter(str(file_path))
        text, _, marker_images = text_from_rendered(rendered)

        return self._save_marker_images(text, marker_images)

    def _save_marker_images(
        self,
        content: str,
        marker_images: dict[str, Any],
    ) -> tuple[str, list[dict[str, str]]]:
        images: list[dict[str, str]] = []

        try:
            for index, (filename, pil_image) in enumerate(
                marker_images.items(),
                start=1,
            ):
                caption = f"圖{index}"
                img_bytes = BytesIO()
                pil_image.save(img_bytes, format="PNG")
                img_data = img_bytes.getvalue()

                absolute_path, url = FileUtil.save_image_file(img_data, "image.png")

                content = content.replace(f"![]({filename})", f"![{caption}]({url})")

                images.append(
                    {
                        "alt": caption,
                        "url": url,
                        "path": absolute_path,
                    },
                )
        except Exception:
            FileUtil.delete_files([img["path"] for img in images])
            raise

        return content, images

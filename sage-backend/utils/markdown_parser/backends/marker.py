from io import BytesIO
from pathlib import Path
from typing import Any

import pymupdf
from marker.config.parser import ConfigParser
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
from marker.output import text_from_rendered
from marker.processors.reference import ReferenceProcessor
from marker.schema import BlockTypes
from marker.schema.document import Document

from utils.file_util import FileUtil
from utils.markdown_parser.assembly import build_steps
from utils.markdown_parser.backends import (
    marker_patches,  # noqa: F401  installs marker/markdownify patches at import
)
from utils.markdown_parser.base import (
    CONVERSION_TIMEOUT_SECONDS,
    ImageAsset,
    MarkdownParser,
    RenderResult,
    cleanup_files_on_failure,
    escape_image_alt,
)
from utils.markdown_parser.steps.code import (
    strip_continuation_arrows,
    unwrap_promoted_code_headings,
)
from utils.markdown_parser.toc.context import toc_reconstruction

# Drop ReferenceProcessor: its <span id> anchors and [n](#page-X-Y) links are noise.
_PROCESSORS_WITHOUT_REFERENCE = [
    f"{p.__module__}.{p.__qualname__}"
    for p in PdfConverter.default_processors
    if p is not ReferenceProcessor
]


def _containment(inner: tuple[float, ...], outer: tuple[float, ...]) -> float:
    """Fraction of ``inner`` bbox area that lies within ``outer`` (both x0,y0,x1,y1)."""
    ix0 = max(inner[0], outer[0])
    iy0 = max(inner[1], outer[1])
    ix1 = min(inner[2], outer[2])
    iy1 = min(inner[3], outer[3])
    inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
    area = max(0.0, inner[2] - inner[0]) * max(0.0, inner[3] - inner[1])
    return inter / area if area else 0.0


# Pixmap channel count (minus alpha) at or above which the colorspace is CMYK or
# wider and must be converted to RGB before encoding to PNG.
_CMYK_MIN_CHANNELS = 4


def _extract_raster_png(pdf: pymupdf.Document, xref: int) -> bytes | None:
    try:
        pix = pymupdf.Pixmap(pdf, xref)
        if pix.n - pix.alpha >= _CMYK_MIN_CHANNELS:  # CMYK / DeviceN -> RGB
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        png_bytes: bytes = pix.tobytes("png")
    except Exception:
        return None
    else:
        return png_bytes


class MarkerMarkdownParser(MarkdownParser):
    mode = "marker"

    def _render(self, file_path: Path) -> RenderResult:
        marker_config = {
            "output_format": "markdown",
            "timeout": CONVERSION_TIMEOUT_SECONDS,
            "use_llm": False,
            # Drop internal \ref/\cite GoTo links (render as dangling [n](#...)).
            "disable_links": True,
            # Text-layer only: re-OCR emits half-width punctuation and misreads CJK
            # numerals ("一"->"1"). Our inputs always have a text layer.
            "disable_ocr": True,
        }
        config_parser = ConfigParser(marker_config)

        converter = PdfConverter(
            config=config_parser.generate_config_dict(),
            artifact_dict=create_model_dict(),
            processor_list=_PROCESSORS_WITHOUT_REFERENCE,
            renderer=config_parser.get_renderer(),
            llm_service=config_parser.get_llm_service(),
        )

        document = converter.build_document(str(file_path))

        # Grab raster pixels + captions from the doc structure before it's torn down.
        raster_overrides = self._embedded_raster_overrides(document, file_path)
        figure_captions = self._figure_captions(document)

        renderer = converter.resolve_dependencies(converter.renderer)
        # marker's patched TOC serializer stashes rebuilt lists in toc_blocks here.
        with toc_reconstruction(
            str(file_path),
            mode=self.mode,
            file_name=file_path.name,
        ) as toc_blocks:
            rendered = renderer(document)

        text, _, marker_images = text_from_rendered(rendered)

        content, images = self._save_marker_images(
            text,
            marker_images,
            raster_overrides,
            figure_captions,
        )
        steps = build_steps(
            pdf_path=str(file_path),
            toc_blocks=toc_blocks,
            strip_redundant_toc_heading=True,
            # marker mis-renders appendix code listings; clean them before tables.
            pre_table_steps=[unwrap_promoted_code_headings, strip_continuation_arrows],
        )
        return RenderResult(content=content, images=images, steps=steps)

    # Figure/Picture block types whose crop can be replaced by the embedded raster.
    _IMAGE_BLOCK_TYPES = (BlockTypes.Figure, BlockTypes.Picture)
    _FIGURE_GROUP_TYPES = (BlockTypes.FigureGroup, BlockTypes.PictureGroup)
    # A figure's detected polygon must cover at least this fraction of an embedded
    # raster for us to treat that raster as the figure's true pixels.
    _RASTER_CONTAINMENT_MIN = 0.6

    @classmethod
    def _embedded_raster_overrides(
        cls,
        document: Document,
        pdf_path: Path,
    ) -> dict[str, bytes]:
        """Map figure block path -> clean PNG bytes from the PDF's embedded raster.

        marker's crop polygon can bleed into neighbouring text lines; an overlapping
        embedded raster gives the figure's exact pixels. Vector figures (no raster)
        keep marker's crop.
        """
        overrides: dict[str, bytes] = {}
        try:
            pdf = pymupdf.open(str(pdf_path))
        except Exception:
            return overrides

        try:
            for page in document.pages:
                page_index = page.page_id
                if page_index is None or page_index >= pdf.page_count:
                    continue

                pdf_page = pdf[page_index]
                rasters = [
                    r for r in pdf_page.get_image_info(xrefs=True) if r.get("xref")
                ]
                if not rasters:
                    continue

                # marker coordinates are at render resolution; scale figure polygons
                # to the PDF's point space to compare with raster bboxes.
                page_w = page.polygon.width
                page_h = page.polygon.height
                if not page_w or not page_h:
                    continue
                scale_x = pdf_page.rect.width / page_w
                scale_y = pdf_page.rect.height / page_h

                figures = page.contained_blocks(document, cls._IMAGE_BLOCK_TYPES)
                for figure in figures:
                    fx0, fy0, fx1, fy1 = figure.polygon.bbox
                    figure_bbox = (
                        fx0 * scale_x,
                        fy0 * scale_y,
                        fx1 * scale_x,
                        fy1 * scale_y,
                    )
                    best = max(
                        rasters,
                        key=lambda r: _containment(r["bbox"], figure_bbox),
                        default=None,
                    )
                    if best is None:
                        continue
                    if _containment(best["bbox"], figure_bbox) < cls._RASTER_CONTAINMENT_MIN:
                        continue
                    png = _extract_raster_png(pdf, best["xref"])
                    if png is not None:
                        overrides[figure.id.to_path()] = png
        finally:
            pdf.close()

        return overrides

    @classmethod
    def _figure_captions(cls, document: Document) -> dict[str, str]:
        # Caption from marker's FigureGroup association -> used as the image alt text.
        captions: dict[str, str] = {}
        for page in document.pages:
            for group in page.contained_blocks(document, cls._FIGURE_GROUP_TYPES):
                figure_path: str | None = None
                caption_text = ""
                for child_id in group.structure or []:
                    child = page.get_block(child_id)
                    if child is None:
                        continue
                    if child.block_type in cls._IMAGE_BLOCK_TYPES:
                        figure_path = child.id.to_path()
                    elif child.block_type == BlockTypes.Caption:
                        caption_text = child.raw_text(document).strip()
                if figure_path and caption_text:
                    captions[figure_path] = caption_text
        return captions

    def _save_marker_images(
        self,
        content: str,
        marker_images: dict[str, Any],
        raster_overrides: dict[str, bytes],
        figure_captions: dict[str, str],
    ) -> tuple[str, list[ImageAsset]]:
        images: list[ImageAsset] = []

        with cleanup_files_on_failure(images):
            for index, (filename, pil_image) in enumerate(
                marker_images.items(),
                start=1,
            ):
                block_path = Path(filename).stem
                caption = figure_captions.get(block_path) or f"圖{index}"

                # Prefer the PDF's embedded raster (exact bounds, full resolution);
                # fall back to marker's rendered crop for vector figures.
                img_data = raster_overrides.get(block_path)
                if img_data is None:
                    img_bytes = BytesIO()
                    pil_image.save(img_bytes, format="PNG")
                    img_data = img_bytes.getvalue()

                absolute_path, url = FileUtil.save_image_file(img_data, "image.png")

                content = content.replace(
                    f"![]({filename})",
                    f"![{escape_image_alt(caption)}]({url})",
                )

                images.append(ImageAsset(alt=caption, url=url, path=absolute_path))

        return content, images

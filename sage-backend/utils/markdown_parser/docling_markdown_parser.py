import asyncio
import time
from io import BytesIO
from pathlib import Path

import structlog
from docling.backend.docling_parse_backend import (
    DoclingParseDocumentBackend,
    DoclingParsePageBackend,
)
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import DocumentStream, InputFormat
from docling.datamodel.layout_model_specs import DOCLING_LAYOUT_EGRET_XLARGE
from docling.datamodel.pipeline_options import (
    LayoutOptions,
    PdfPipelineOptions,
    TableFormerMode,
    TableStructureOptions,
)
from docling.document_converter import (
    DocumentConverter,
    PdfFormatOption,
    WordFormatOption,
)
from docling_core.types.doc import (
    DoclingDocument,
    ImageRef,
    ImageRefMode,
    PictureItem,
    Size,
)
from docling_parse.pdf_parsers import DecodePageConfig as _DecodePageConfig
from hierarchical.postprocessor import ResultPostprocessor

from utils.file_util import FileUtil
from utils.markdown_parser.base import MarkdownParser

logger = structlog.get_logger()


def _ensure_parsed_without_font_split(self: DoclingParsePageBackend) -> None:
    """Rebind of DoclingParsePageBackend._ensure_parsed with enforce_same_font=False.

    The stock backend hardcodes ``config.enforce_same_font = True``, which splits a
    single visual line at font/script boundaries (CJK vs Latin) into separate
    cells; docling then joins those cells with spaces, injecting spurious spaces
    around full-width punctuation, e.g. a stray space inserted just inside a
    full-width parenthesis pair or before a full-width period.
    docling-parse exposes no converter-level hook for this flag, so we rebind the
    method with the single flag flipped to False. Verified to remove the cell-join
    spaces while keeping layout intact. Pinned to docling==2.75.0 — revisit this
    copy if the upstream method changes.
    """
    if self._dpage is not None:
        return

    config = _DecodePageConfig()
    config.keep_char_cells = True
    config.keep_shapes = False
    config.keep_bitmaps = True
    config.create_word_cells = self._create_words
    config.create_line_cells = self._create_textlines
    config.enforce_same_font = False

    seg_page = self._dp_doc.get_page(self._page_no + 1, config=config)
    for tc in seg_page.textline_cells:
        tc.to_top_left_origin(seg_page.dimension.height)
    for tc in seg_page.char_cells:
        tc.to_top_left_origin(seg_page.dimension.height)
    for tc in seg_page.word_cells:
        tc.to_top_left_origin(seg_page.dimension.height)

    self._dpage = seg_page


DoclingParsePageBackend._ensure_parsed = _ensure_parsed_without_font_split  # type: ignore[method-assign]  # noqa: SLF001


class DoclingMarkdownParser(MarkdownParser):
    async def parse(
        self,
        file_path: Path,
    ) -> tuple[str, list[dict[str, str]]]:
        total_start = time.perf_counter()
        images: list[dict[str, str]] = []

        try:
            input_format = (
                InputFormat.PDF
                if file_path.suffix.lower() == ".pdf"
                else InputFormat.DOCX
            )
            source = DocumentStream(
                name=file_path.name,
                stream=BytesIO(file_path.read_bytes()),
            )
            content, images = await asyncio.to_thread(
                self._process,
                source,
                input_format,
                file_path,
            )

            total_time = time.perf_counter() - total_start
            logger.info(
                "document_conversion_completed",
                file_name=file_path.name,
                duration_seconds=round(total_time, 2),
                images_count=len(images),
                content_length=len(content),
                mode="docling",
            )
        except Exception as e:
            total_time = time.perf_counter() - total_start
            logger.exception(
                "document_conversion_failed",
                file_name=file_path.name,
                duration_seconds=round(total_time, 2),
                error=str(e),
                mode="docling",
            )

            if images:
                FileUtil.delete_files([img["file_path"] for img in images])
                images = []

            raise

        return content, images

    def _process(
        self,
        source: DocumentStream,
        input_format: InputFormat,
        file_path: Path,
    ) -> tuple[str, list[dict[str, str]]]:
        try:
            # Memory leak mitigation: Create fresh converter for each conversion
            # Reference: https://github.com/docling-project/docling/issues/2209
            converter = self._create_standard_converter(input_format)

            result = converter.convert(source)

            if input_format == InputFormat.PDF:
                ResultPostprocessor(result, source=file_path).process()

            images = self._save_and_format_images(result.document)

            content = result.document.export_to_markdown(
                image_mode=ImageRefMode.REFERENCED,
            )

            content = self._replace_image_alts(content, images)

            return content, images
        finally:
            # Memory leak mitigation: Manually unload backend after conversion
            # Reference: https://github.com/docling-project/docling/issues/2209
            try:
                result.input._backend.unload()  # noqa: SLF001
            except Exception as unload_error:
                logger.warning(
                    "document_backend_unload_failed",
                    error=str(unload_error),
                )

    def _replace_image_alts(
        self,
        content: str,
        images: list[dict[str, str]],
    ) -> str:
        """Replace generic 'Image' alt text with actual captions in markdown."""
        for img in images:
            old_pattern = f"![Image]({img['url']})"
            new_pattern = f"![{img['alt']}]({img['url']})"
            content = content.replace(old_pattern, new_pattern)
        return content

    def _save_and_format_images(
        self,
        document: DoclingDocument,
    ) -> list[dict[str, str]]:
        picture_items: list[PictureItem] = [
            element
            for element, _ in document.iterate_items()
            if isinstance(element, PictureItem)
        ]

        images: list[dict[str, str]] = []

        try:
            for index, picture in enumerate(picture_items, start=1):
                caption = f"圖{index}"
                pil_image = picture.get_image(document)

                if not pil_image:
                    # Use error placeholder image
                    caption = f"圖{index} (無法讀取)"
                    error_image_path = Path("/app/static/images/error_placeholder.png")

                    logger.warning(
                        "document_image_retrieval_failed",
                        caption=caption,
                        index=index,
                    )

                    img_data = error_image_path.read_bytes()
                else:
                    img_bytes = BytesIO()
                    pil_image.save(img_bytes, format="PNG")
                    img_data = img_bytes.getvalue()

                absolute_path, url = FileUtil.save_image_file(img_data, "image.png")

                if not picture.image:
                    picture.image = ImageRef(
                        mimetype="image/png",
                        dpi=72,
                        size=Size(width=400, height=300),
                        uri=Path(url),
                    )
                else:
                    picture.image.uri = Path(url)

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

        return images

    def _create_standard_converter(
        self,
        input_format: InputFormat,
    ) -> DocumentConverter:
        """Create a fresh DocumentConverter instance.

        Creating a new converter for each conversion prevents memory leaks
        from accumulated backend resources and formula enrichment models.
        References:
        - https://github.com/docling-project/docling/issues/2209
        - https://github.com/docling-project/docling/issues/1886

        Args:
            input_format: The input format to initialize pipeline for
        """

        converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_options=PdfPipelineOptions(
                        accelerator_options=AcceleratorOptions(
                            device=AcceleratorDevice.CUDA,
                            cuda_use_flash_attention2=False,
                        ),
                        do_ocr=False,
                        generate_picture_images=True,
                        do_formula_enrichment=True,
                        do_code_enrichment=True,
                        images_scale=2.0,
                        layout_options=LayoutOptions(
                            model_spec=DOCLING_LAYOUT_EGRET_XLARGE,
                        ),
                        table_structure_options=TableStructureOptions(
                            mode=TableFormerMode.ACCURATE,
                        ),
                        document_timeout=300,
                    ),
                    backend=DoclingParseDocumentBackend,
                ),
                InputFormat.DOCX: WordFormatOption(),
            },
        )
        converter.initialize_pipeline(input_format)
        return converter

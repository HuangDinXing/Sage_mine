from io import BytesIO
from pathlib import Path

import structlog
from docling.backend.docling_parse_v4_backend import DoclingParseV4DocumentBackend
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
from docling_core.transforms.serializer.markdown import (
    MarkdownDocSerializer,
    MarkdownParams,
)
from docling_core.types.doc import (
    DoclingDocument,
    ImageRef,
    ImageRefMode,
    PictureItem,
    Size,
)
from docling_core.types.doc.document import DOCUMENT_TOKENS_EXPORT_LABELS
from hierarchical.postprocessor import ResultPostprocessor
from PIL import Image

from utils.file_util import FileUtil
from utils.markdown_parser.assembly import build_steps
from utils.markdown_parser.backends.docling_serializers import (
    CaptionedPictureSerializer,
    TocAwareTableSerializer,
)
from utils.markdown_parser.base import (
    CONVERSION_TIMEOUT_SECONDS,
    ImageAsset,
    MarkdownParser,
    RenderResult,
    cleanup_files_on_failure,
)
from utils.markdown_parser.toc.context import toc_reconstruction

logger = structlog.get_logger()

# App static asset shown when a picture's pixels can't be decoded.
_ERROR_PLACEHOLDER = (
    Path(__file__).resolve().parents[3] / "static" / "images" / "error_placeholder.png"
)


def _load_error_placeholder() -> bytes:
    """PNG bytes for an undecodable picture; a generated grey box if the asset is missing."""
    try:
        return _ERROR_PLACEHOLDER.read_bytes()
    except OSError:
        logger.warning("error_placeholder_missing", path=str(_ERROR_PLACEHOLDER))
        buffer = BytesIO()
        Image.new("RGB", (400, 300), (238, 238, 238)).save(buffer, format="PNG")
        return buffer.getvalue()


class DoclingMarkdownParser(MarkdownParser):
    mode = "docling"

    def _render(self, file_path: Path) -> RenderResult:
        input_format = (
            InputFormat.PDF
            if file_path.suffix.lower() == ".pdf"
            else InputFormat.DOCX
        )
        source = DocumentStream(
            name=file_path.name,
            stream=BytesIO(file_path.read_bytes()),
        )
        try:
            converter = self._create_standard_converter(input_format)

            result = converter.convert(source)

            if input_format == InputFormat.PDF:
                ResultPostprocessor(result, source=file_path).process()

            images, alt_by_ref = self._save_and_format_images(result.document)

            pdf_for_toc = (
                str(file_path) if input_format == InputFormat.PDF else None
            )
            with toc_reconstruction(
                pdf_for_toc,
                mode=self.mode,
                file_name=file_path.name,
            ) as toc_blocks:
                content = self._serialize_markdown(result.document, alt_by_ref)

            steps = build_steps(
                pdf_path=str(file_path) if input_format == InputFormat.PDF else None,
                toc_blocks=toc_blocks,
            )
            return RenderResult(content=content, images=images, steps=steps)
        finally:
            # Manually unload the backend — docling leaks it otherwise (#2209).
            try:
                result.input._backend.unload()  # noqa: SLF001
            except Exception as unload_error:
                logger.warning(
                    "document_backend_unload_failed",
                    error=str(unload_error),
                )

    def _serialize_markdown(
        self,
        document: DoclingDocument,
        alt_by_ref: dict[str, str],
    ) -> str:
        # Custom component serializers emit the right image alt/caption order and
        # the TOC placeholder at serialization time -- replacing two post-passes
        # and the global MarkdownTableSerializer monkeypatch. escape_html=False
        # keeps '&' literal (docling would emit '&amp;'); in-cell pipes are still
        # escaped as &#124; inside the table serializer, so tables stay valid.
        serializer = MarkdownDocSerializer(
            doc=document,
            picture_serializer=CaptionedPictureSerializer(alt_by_ref),
            table_serializer=TocAwareTableSerializer(),
            params=MarkdownParams(
                labels=DOCUMENT_TOKENS_EXPORT_LABELS,
                image_mode=ImageRefMode.REFERENCED,
                escape_html=False,
            ),
        )
        return serializer.serialize().text

    def _save_and_format_images(
        self,
        document: DoclingDocument,
    ) -> tuple[list[ImageAsset], dict[str, str]]:
        picture_items: list[PictureItem] = [
            element
            for element, _ in document.iterate_items()
            if isinstance(element, PictureItem)
        ]

        images: list[ImageAsset] = []
        # Picture self_ref -> alt text, consumed by CaptionedPictureSerializer.
        alt_by_ref: dict[str, str] = {}

        with cleanup_files_on_failure(images):
            for index, picture in enumerate(picture_items, start=1):
                caption = picture.caption_text(document).strip() or f"圖{index}"
                pil_image = picture.get_image(document)

                if not pil_image:
                    caption = f"{caption} (無法讀取)"
                    logger.warning(
                        "document_image_retrieval_failed",
                        caption=caption,
                        index=index,
                    )
                    img_data = _load_error_placeholder()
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

                images.append(ImageAsset(alt=caption, url=url, path=absolute_path))
                alt_by_ref[picture.self_ref] = caption
        return images, alt_by_ref

    def _create_standard_converter(
        self,
        input_format: InputFormat,
    ) -> DocumentConverter:
        # Fresh converter per conversion; reuse leaks backend/enrichment memory
        # (docling #2209, #1886).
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
                        images_scale=3.0,
                        layout_options=LayoutOptions(
                            model_spec=DOCLING_LAYOUT_EGRET_XLARGE,
                        ),
                        table_structure_options=TableStructureOptions(
                            mode=TableFormerMode.ACCURATE,
                        ),
                        document_timeout=CONVERSION_TIMEOUT_SECONDS,
                    ),
                    # V4 (word/char-level cells): better CJK/Latin spacing than the old backend.
                    backend=DoclingParseV4DocumentBackend,
                ),
                InputFormat.DOCX: WordFormatOption(),
            },
        )
        converter.initialize_pipeline(input_format)
        return converter

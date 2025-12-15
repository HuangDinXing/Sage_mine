import asyncio
import time
from io import BytesIO
from pathlib import Path

from docling.backend.pypdfium2_backend import PyPdfiumDocumentBackend
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import DocumentStream, InputFormat
from docling.datamodel.pipeline_options import (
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
    DocItemLabel,
    DoclingDocument,
    ImageRef,
    ImageRefMode,
    PictureItem,
    Size,
)

from utils import FileUtil, logger
from utils.config import Config


class FileToMarkdown:
    def __init__(self, config: Config):
        self.__config = config

        self.__converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_options=PdfPipelineOptions(
                        accelerator_options=AcceleratorOptions(
                            device=AcceleratorDevice.CUDA,
                            cuda_use_flash_attention2=True,
                        ),
                        generate_picture_images=True,
                        do_formula_enrichment=True,
                        table_structure_options=TableStructureOptions(
                            mode=TableFormerMode.ACCURATE,
                        ),
                        document_timeout=300,
                        backend=PyPdfiumDocumentBackend,
                    ),
                ),
                InputFormat.DOCX: WordFormatOption(),
            },
        )
        self.__converter.initialize_pipeline(InputFormat.PDF)
        self.__converter.initialize_pipeline(InputFormat.DOCX)

    async def convert(self, file_path: Path) -> tuple[str, list[dict[str, str]]]:
        total_start = time.perf_counter()
        images = []

        try:
            source = DocumentStream(
                name=file_path.name,
                stream=BytesIO(file_path.read_bytes()),
            )

            content, images = await asyncio.to_thread(self._process, source)

            total_time = time.perf_counter() - total_start
            logger.info(
                f"Document conversion completed successfully - "
                f"file: {file_path.name}, time: {total_time:.2f}s, "
                f"images: {len(images)}, content: {len(content)} chars",
            )
        except Exception as e:
            total_time = time.perf_counter() - total_start
            logger.error(
                f"Document conversion failed - "
                f"file: {file_path.name}, time: {total_time:.2f}s, error: {e}",
                exc_info=True,
            )

            if images:
                FileUtil.delete_files([img["file_path"] for img in images])
                images = []

            raise

        return content, images

    def _process(
        self,
        source: DocumentStream,
    ) -> tuple[str, list[dict[str, str]]]:
        result = self.__converter.convert(source)

        images = self._save_and_format_images(result.document)

        content = result.document.export_to_markdown(
            image_mode=ImageRefMode.REFERENCED,
        )

        content = self._replace_image_alts(content, images)

        return content, images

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
                        f"Failed to retrieve image, using error placeholder - "
                        f"caption: {caption}, index: {index}",
                    )

                    img_data = error_image_path.read_bytes()
                else:
                    img_bytes = BytesIO()
                    pil_image.save(img_bytes, format="PNG")
                    img_data = img_bytes.getvalue()

                absolute_path, url = FileUtil.save_image_file(
                    img_data,
                    "image.png",
                    self.__config,
                )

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

                # Set caption to "圖{index}"
                caption_item = document.add_text(
                    label=DocItemLabel.CAPTION,
                    text=caption,
                    parent=picture,
                ).get_ref()
                picture.captions = [caption_item]
        except Exception:
            FileUtil.delete_files([img["path"] for img in images])
            raise

        return images

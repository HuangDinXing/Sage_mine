import asyncio
import time
from io import BytesIO
from pathlib import Path
from typing import Any

from marker.config.parser import ConfigParser
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
from marker.output import text_from_rendered

from utils import FileUtil
from utils.config import Config
from utils.file_to_markdown import FileToMarkdown
from utils.logging_config import get_logger

logger = get_logger(__name__)


class MarkerFileToMarkdown(FileToMarkdown):
    def __init__(self, config: Config):
        self.__config = config

    async def convert(self, file_path: Path) -> tuple[str, list[dict[str, str]]]:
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

    def _process_with_marker(self, file_path: Path) -> tuple[str, list[dict[str, str]]]:
        marker_config = {
            "use_llm": True,
            "gemini_model_name": "gemini-3-flash-preview",
            "gemini_api_key": self.__config.google_api_key,
            "output_format": "markdown",
            "timeout": 300,
        }
        config_parser = ConfigParser(marker_config)

        converter = PdfConverter(
            config=config_parser.generate_config_dict(),
            artifact_dict=create_model_dict(),
            processor_list=config_parser.get_processors(),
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

                absolute_path, url = FileUtil.save_image_file(
                    img_data,
                    "image.png",
                    self.__config,
                )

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

import asyncio
import time
from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import structlog

from utils.file_util import FileUtil
from utils.markdown_parser.pipeline import MarkdownStep, run_steps

logger = structlog.get_logger()


class ParsingError(Exception):
    """Base class for markdown parsing failures."""


# Max seconds for a single document conversion (both backends).
CONVERSION_TIMEOUT_SECONDS = 600


@dataclass
class ImageAsset:
    """A saved image: alt text, served URL, and on-disk path (for cleanup)."""

    alt: str
    url: str
    path: str


def escape_image_alt(text: str) -> str:
    """Backslash-escape characters that would close an ``![alt](url)`` label.

    Captions become alt text verbatim; a literal ``]`` (or ``[``) ends the
    label early and the image link stops parsing downstream.
    """
    return text.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


@contextmanager
def cleanup_files_on_failure(images: list[ImageAsset]) -> Iterator[None]:
    try:
        yield
    except Exception:
        FileUtil.delete_files([img.path for img in images])
        raise


@dataclass
class RenderResult:
    content: str
    images: list[ImageAsset]
    steps: list[MarkdownStep]


class MarkdownParser(ABC):
    """PDF/DOCX -> Markdown backend, Template Method: parse -> _convert -> _render (hook)."""

    #: Backend name used in log events ("marker" / "docling").
    mode: ClassVar[str]

    async def parse(
        self,
        file_path: Path,
    ) -> tuple[str, list[ImageAsset]]:
        """Return (markdown, images); each image has alt/url/path. Cleans up on failure."""
        total_start = time.perf_counter()
        images: list[ImageAsset] = []
        try:
            content, images = await asyncio.to_thread(self._convert, file_path)
            logger.info(
                "document_conversion_completed",
                file_name=file_path.name,
                duration_seconds=round(time.perf_counter() - total_start, 2),
                images_count=len(images),
                content_length=len(content),
                mode=self.mode,
            )
        except Exception as e:
            logger.exception(
                "document_conversion_failed",
                file_name=file_path.name,
                duration_seconds=round(time.perf_counter() - total_start, 2),
                error=str(e),
                mode=self.mode,
            )

            if images:
                FileUtil.delete_files([img.path for img in images])
                images = []

            raise

        return content, images

    def _convert(
        self,
        file_path: Path,
    ) -> tuple[str, list[ImageAsset]]:
        rendered = self._render(file_path)
        content = run_steps(rendered.content, rendered.steps)
        return content, rendered.images

    @abstractmethod
    def _render(self, file_path: Path) -> RenderResult:
        ...

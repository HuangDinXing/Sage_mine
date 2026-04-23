from abc import ABC, abstractmethod
from pathlib import Path


class ParsingError(Exception):
    """Base class for markdown parsing failures."""


class MarkdownParser(ABC):
    @abstractmethod
    async def parse(
        self,
        file_path: Path,
    ) -> tuple[str, list[dict[str, str]]]:
        """Parse a document file into markdown content.

        Args:
            file_path: Path to the document file (.pdf or .docx).

        Returns:
            A tuple of (markdown_content, images) where images is a list of
            dicts with keys "alt", "url", and "path".

        Raises:
            ParsingError: If the parsing process fails.
        """
        ...

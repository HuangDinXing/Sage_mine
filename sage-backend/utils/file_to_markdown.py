from abc import ABC, abstractmethod
from pathlib import Path


class FileToMarkdown(ABC):
    @abstractmethod
    async def convert(
        self,
        file_path: Path,
    ) -> tuple[str, list[dict[str, str]]]:
        ...

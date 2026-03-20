from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from exceptions.exceptions import ValidationError

if TYPE_CHECKING:
    from schemas import ThesisResponse


class ExportError(ValidationError):
    """Base class for export failures."""


class Exporter(ABC):
    @abstractmethod
    def export(self, content_with_metadata: str, thesis: ThesisResponse) -> str:
        """Convert processed content to the target format.

        Args:
            content_with_metadata: Fully processed markdown content with YAML metadata.
            thesis: The thesis being exported (for ID, logging, etc.).

        Returns:
            Path to the generated file.

        Raises:
            ExportError: If the export process fails.
        """
        ...

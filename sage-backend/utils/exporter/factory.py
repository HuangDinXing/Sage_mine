from typing import ClassVar

from utils.exporter.base import Exporter
from utils.exporter.docx_exporter import DocxExporter
from utils.exporter.pdf_exporter import PdfExporter


class UnsupportedExportFormatError(ValueError):
    """Raised when an unsupported export format is requested."""

    def __init__(self, format_type: str) -> None:
        super().__init__(f"Unsupported export format: {format_type!r}")


class ExporterFactory:
    _exporters: ClassVar[dict[str, Exporter]] = {
        "pdf": PdfExporter(),
        "docx": DocxExporter(),
    }

    @classmethod
    def get_exporter(cls, format_type: str) -> Exporter:
        exporter = cls._exporters.get(format_type)

        if exporter is None:
            raise UnsupportedExportFormatError(format_type)

        return exporter

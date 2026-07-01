from schemas.user.user_config import ConversionMode
from utils.markdown_parser.base import MarkdownParser, ParsingError


class UnsupportedParsingError(ParsingError):
    """Raised when an unsupported file extension is requested."""

    def __init__(self, file_extension: str) -> None:
        super().__init__(f"Unsupported file extension: {file_extension!r}")


class MarkdownParserFactory:
    def __init__(
        self,
        docling_parser: MarkdownParser,
        marker_parser: MarkdownParser,
    ) -> None:
        self._parsers: dict[str, MarkdownParser] = {
            "docling": docling_parser,
            "marker": marker_parser,
        }

    def get_parser(
        self,
        file_extension: str,
        conversion_mode: ConversionMode = ConversionMode.MARKER,
    ) -> MarkdownParser:
        """Pick the backend: DOCX -> docling (marker can't read it), PDF -> user preference."""
        ext = file_extension.lower()

        if ext not in (".pdf", ".docx"):
            raise UnsupportedParsingError(ext)

        if ext == ".docx":
            return self._parsers["docling"]

        if conversion_mode == ConversionMode.MARKER:
            return self._parsers["marker"]

        return self._parsers["docling"]

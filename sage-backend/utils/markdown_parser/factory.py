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
        conversion_mode: ConversionMode = ConversionMode.DOCLING,
    ) -> MarkdownParser:
        """Select the appropriate parser based on file type and user preference.

        Args:
            file_extension: File extension including dot (e.g. ".pdf", ".docx").
            conversion_mode: User's preferred conversion backend.

        Returns:
            The appropriate MarkdownParser instance.

        Raises:
            UnsupportedParsingError: If the file extension is not supported.
        """
        ext = file_extension.lower()

        if ext not in (".pdf", ".docx"):
            raise UnsupportedParsingError(ext)

        # DOCX always uses docling; marker doesn't support it
        if ext == ".docx":
            return self._parsers["docling"]

        # PDF respects user preference
        if conversion_mode == ConversionMode.MARKER:
            return self._parsers["marker"]

        return self._parsers["docling"]

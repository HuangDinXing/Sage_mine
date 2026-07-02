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
        mineru_pipeline_parser: MarkdownParser,
        mineru_vlm_parser: MarkdownParser,
        mineru_vlm_high_parser: MarkdownParser,
    ) -> None:
        self._parsers: dict[ConversionMode, MarkdownParser] = {
            ConversionMode.DOCLING: docling_parser,
            ConversionMode.MARKER: marker_parser,
            ConversionMode.MINERU_PIPELINE: mineru_pipeline_parser,
            ConversionMode.MINERU_VLM: mineru_vlm_parser,
            ConversionMode.MINERU_VLM_HIGH: mineru_vlm_high_parser,
        }

    def get_parser(
        self,
        file_extension: str,
        conversion_mode: ConversionMode = ConversionMode.MINERU_PIPELINE,
    ) -> MarkdownParser:
        """Pick the backend: DOCX -> docling (others can't read it), PDF -> user preference."""
        ext = file_extension.lower()

        if ext not in (".pdf", ".docx"):
            raise UnsupportedParsingError(ext)

        if ext == ".docx":
            return self._parsers[ConversionMode.DOCLING]

        return self._parsers[conversion_mode]

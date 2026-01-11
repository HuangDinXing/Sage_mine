import asyncio
from pathlib import Path
from typing import Any

from pypandoc import convert_text  # type: ignore[import-untyped]

from models.thesis.thesis import ThesisResponse
from utils.converter.bibtex_generator import BibTeXGenerator
from utils.converter.config import CSL_STYLES, TemplateConfigFactory
from utils.converter.thesis_formatter import ThesisFormatter
from utils.file_util import FileUtil
from utils.logging_config import get_logger

logger = get_logger(__name__)


class DocxConversionError(Exception):
    """Custom exception for DOCX conversion failures."""


class DocxConverter:
    def __init__(
        self,
        thesis_formatter: ThesisFormatter,
        bibtex_generator: BibTeXGenerator,
    ) -> None:
        self.__thesis_formatter = thesis_formatter
        self.__bibtex_generator = bibtex_generator
        Path("/app/files/docx").mkdir(parents=True, exist_ok=True)
        Path("/app/pandoc_log").mkdir(parents=True, exist_ok=True)

    def __create_docx_file_path(self) -> str:
        filename = FileUtil.generate_random_filename("docx")
        absolute_docx_path = f"/app/files/docx/{filename}"
        Path(absolute_docx_path).parent.mkdir(parents=True, exist_ok=True)
        return absolute_docx_path

    def __get_docx_template_path(self, template_name: str) -> str:
        return f"/app/config/docx_templates/{template_name}_template.docx"

    def __append_references_section(self, content: str) -> str:
        # TODO: add multi language support
        return content.rstrip() + "\n\n# 參考文獻\n\n"

    async def convert_to_docx_async(self, thesis: ThesisResponse) -> str:
        return await asyncio.to_thread(self.convert_to_docx, thesis)

    def convert_to_docx(self, thesis: ThesisResponse) -> str:
        logger.info("docx_conversion_started", thesis_id=str(thesis.id))

        bibtex_path = self.__bibtex_generator.generate_bibtex_from_thesis(thesis)
        absolute_path = self.__create_docx_file_path()
        content = self.__thesis_formatter.format_content(
            self.__append_references_section(thesis.content or ""),
        )

        metadata = self.__build_metadata(thesis, bibtex_path)
        template_path = self.__get_docx_template_path(
            thesis.format_settings.template_name,
        )

        try:
            convert_text(
                metadata + content,
                "docx",
                format="markdown",
                outputfile=absolute_path,
                extra_args=[
                    "--standalone",
                    "--citeproc",
                    "--resource-path",
                    "./:./images/:./files/images/",
                    "--log",
                    f"/app/pandoc_log/pandoc_conversion_{thesis.id}.log",
                    "--reference-doc",
                    template_path,
                ],
                filters=["pandoc-crossref"],
            )

            if not Path(absolute_path).exists():
                msg = f"Thesis {thesis.id} DOCX conversion failed"
                raise DocxConversionError(msg)

            logger.info("docx_conversion_completed", thesis_id=str(thesis.id))

            return absolute_path
        finally:
            if bibtex_path:
                FileUtil.delete_file(bibtex_path)

    def __build_metadata(
        self,
        thesis: ThesisResponse,
        bibliography_file: str | None = None,
    ) -> str:
        template_config = TemplateConfigFactory.get_template_config(
            thesis.format_settings.template_name,
        )

        format_settings = thesis.format_settings
        metadata: dict[str, Any] = {
            # Document Structure
            "toc": template_config.enable_toc,
            "toc-depth": template_config.toc_depth,
            "toc-title": "目錄",
            "numbersections": template_config.enable_section_numbering,
            "secnumdepth": template_config.section_numbering_depth,
            # Cross-reference
            "figureTitle": format_settings.figure_caption_prefix,
            "tableTitle": format_settings.table_caption_prefix,
            "figPrefix": format_settings.figure_caption_prefix,
            "tblPrefix": format_settings.table_caption_prefix,
            "eqnPrefix": format_settings.equation_prefix,
        }

        # Conditional bibliography metadata
        if bibliography_file:
            metadata.update(
                {
                    "bibliography": bibliography_file,
                    "csl": CSL_STYLES.get(
                        thesis.format_settings.csl_style,
                        CSL_STYLES["ieee"],
                    ),
                },
            )

        # Add conditional metadata
        if thesis.title:
            # Ensure title handles Chinese characters correctly
            safe_title = thesis.title.replace('"', '\\"')
            metadata["title"] = f'"{safe_title}"'

        if thesis.authors:
            authors = [author.name for author in thesis.authors]
            if len(authors) == 1:
                metadata["author"] = (
                    f'"{authors[0].replace(chr(34), chr(92) + chr(34))}"'
                )
            else:
                metadata["author"] = (
                    f"[{', '.join(f'"{a.replace(chr(34), chr(92) + chr(34))}"' for a in authors)}]"
                )

        if thesis.references:
            metadata["nocite"] = '"@*"'

        # Build metadata string
        metadata_lines = ["---"]

        for key, value in metadata.items():
            if isinstance(value, list):
                if len(value) == 1:
                    metadata_lines.append(f"{key}: {value[0]}")
                else:
                    metadata_lines.append(f"{key}:")
                    metadata_lines.extend(f"  - {item}" for item in value)
            else:
                metadata_lines.append(f"{key}: {value}")

        metadata_lines.extend(["---", ""])
        return "\n".join(metadata_lines)

import asyncio
from pathlib import Path

from pypandoc import convert_text  # type: ignore[import-untyped]

from models import ThesisResponse
from utils.converter.bibtex_generator import BibTeXGenerator
from utils.converter.config import CSL_STYLES, TemplateConfigFactory
from utils.converter.thesis_formatter import ThesisFormatter
from utils.file_util import FileUtil
from utils.logging_config import get_logger

logger = get_logger(__name__)


class PdfConversionError(Exception):
    """Custom exception for PDF conversion failures."""


class PdfConverter:
    relative_pdf_dir = "files/pdfs"

    def __init__(
        self,
        thesis_formatter: ThesisFormatter,
        bibtex_generator: BibTeXGenerator,
    ) -> None:
        self.__thesis_formatter = thesis_formatter
        self.__bibtex_generator = bibtex_generator
        Path("/app/files/pdfs").mkdir(parents=True, exist_ok=True)
        Path("/app/pandoc_log").mkdir(parents=True, exist_ok=True)

    def __create_pdf_file_paths(self) -> tuple[str, str]:
        filename = FileUtil.generate_random_filename("pdf")
        relative_pdf_path = f"{self.relative_pdf_dir}/{filename}"
        absolute_pdf_path = FileUtil.get_absolute_path(relative_pdf_path)
        Path(absolute_pdf_path).parent.mkdir(parents=True, exist_ok=True)
        return relative_pdf_path, absolute_pdf_path

    def __append_references_section(self, content: str) -> str:
        # TODO: add multi language support
        return content.rstrip() + "\n\n# 參考文獻\n\n"

    async def convert_to_pdf_async(self, thesis: ThesisResponse) -> str:
        return await asyncio.to_thread(self.convert_to_pdf, thesis)

    def convert_to_pdf(self, thesis: ThesisResponse) -> str:
        logger.info("pdf_conversion_started", thesis_id=str(thesis.id))

        bibtex_path = self.__bibtex_generator.generate_bibtex_from_thesis(thesis)
        relative_path, absolute_path = self.__create_pdf_file_paths()
        content = self.__thesis_formatter.format_content(
            self.__append_references_section(thesis.content or ""),
        )

        metadata = self.__build_metadata(thesis, bibtex_path)

        try:
            convert_text(
                metadata + content,
                "pdf",
                format="markdown-raw_tex",
                outputfile=absolute_path,
                extra_args=[
                    "--from=markdown-raw_tex",
                    "--standalone",
                    "--citeproc",
                    "--pdf-engine=xelatex",
                    "--resource-path",
                    "./:./images/:./files/images/",
                    "--log",
                    f"/app/pandoc_log/pandoc_conversion_{thesis.id}.log",
                ],
                filters=["pandoc-crossref"],
            )

            if not Path(absolute_path).exists():
                msg = f"Thesis {thesis.id} PDF conversion failed"
                raise PdfConversionError(msg)

            logger.info("pdf_conversion_completed", thesis_id=str(thesis.id))

            return relative_path
        finally:
            if bibtex_path:
                FileUtil.delete_file(bibtex_path)

    def __build_metadata(
        self,
        thesis: ThesisResponse,
        bibliography_file: str | None = None,
    ) -> str:
        tc = TemplateConfigFactory.get_template_config(
            thesis.format_settings.template_name,
        )
        fs = thesis.format_settings

        # Prepare optional field lines
        title_line = (
            f'title: "{thesis.title.replace(chr(34), chr(92) + chr(34))}"'
            if thesis.title
            else ""
        )

        author_line = ""
        if thesis.authors:
            escaped = [
                f'"{a.name.replace(chr(34), chr(92) + chr(34))}"'
                for a in thesis.authors
            ]
            author_line = f"author: {escaped[0] if len(escaped) == 1 else f'[{", ".join(escaped)}]'}"

        bib_lines = ""
        if bibliography_file:
            bib_lines = f"bibliography: {bibliography_file}\ncsl: {CSL_STYLES.get(fs.csl_style, CSL_STYLES['ieee'])}"

        nocite_line = 'nocite: "@*"' if thesis.references else ""

        header_section = ""
        if tc.header_includes:
            lines = ["header-includes:", "  - |", "    ```{=latex}"]
            for item in tc.header_includes:
                lines.extend(f"    {line}" for line in str(item).splitlines())
            lines.append("    ```")
            header_section = "\n".join(lines)

        # Build YAML template
        template = f"""---
fontsize: {tc.font_size}
linestretch: {tc.line_stretch}
mainfont: {tc.main_font}
CJKmainfont: {tc.cjk_font}
geometry: margin={tc.margin}
documentclass: {tc.document_class}
classoption: {tc.class_options}
secnumdepth: {tc.section_numbering_depth}
numbersections: {tc.enable_section_numbering}
figureTitle: {fs.figure_caption_prefix}
tableTitle: {fs.table_caption_prefix}
figPrefix: {fs.figure_caption_prefix}
tblPrefix: {fs.table_caption_prefix}
eqnPrefix: {fs.equation_prefix}
toc: {tc.enable_toc}
toc-depth: {tc.toc_depth}
{title_line}
{author_line}
{bib_lines}
{nocite_line}
{header_section}
---
"""

        # Filter out empty lines and return
        return "\n".join(line for line in template.split("\n") if line.strip()) + "\n"

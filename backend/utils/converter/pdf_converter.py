#!/usr/bin/env python3

import asyncio
from pathlib import Path
from typing import Any

from pypandoc import convert_text  # type: ignore  # noqa: PGH003

from models import Thesis
from utils import logger
from utils.converter.bibtex_generator import BibTeXGenerator
from utils.converter.config import CSL_STYLES, TemplateConfigFactory
from utils.converter.thesis_formatter import ThesisFormatter
from utils.file_util import FileUtil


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

    async def convert_to_pdf_async(self, thesis: Thesis) -> str:
        return await asyncio.to_thread(self.convert_to_pdf, thesis)

    def convert_to_pdf(self, thesis: Thesis) -> str:
        logger.info(f"Thesis {thesis.id} PDF conversion starting")

        bibtex_path = self.__bibtex_generator.generate_bibtex_from_thesis(thesis)
        relative_path, absolute_path = self.__create_pdf_file_paths()
        content = self.__thesis_formatter.format_content(
            self.__append_references_section(thesis.content),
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

            logger.info(f"Thesis {thesis.id} PDF conversion completed")

            return relative_path
        finally:
            if bibtex_path:
                FileUtil.delete_file(bibtex_path)

    def __build_metadata(
        self,
        thesis: Thesis,
        bibliography_file: str | None = None,
    ) -> str:
        template_config = TemplateConfigFactory.get_template_config(
            thesis.format_settings.template_name,
        )

        format_settings = thesis.format_settings
        metadata: dict[str, Any] = {
            # Font and Layout
            "fontsize": template_config.font_size,
            "linestretch": template_config.line_stretch,
            "mainfont": template_config.main_font,
            "CJKmainfont": template_config.cjk_font,
            "geometry": f"margin={template_config.margin}",
            # Document Structure
            "documentclass": template_config.document_class,
            "classoption": template_config.class_options,
            "secnumdepth": template_config.section_numbering_depth,
            "numbersections": template_config.enable_section_numbering,
            # Cross-reference
            "figureTitle": format_settings.figure_caption_prefix,
            "tableTitle": format_settings.table_caption_prefix,
            "figPrefix": format_settings.figure_caption_prefix,
            "tblPrefix": format_settings.table_caption_prefix,
            "eqnPrefix": format_settings.equation_prefix,
            # TOC and References
            "toc": template_config.enable_toc,
            "toc-depth": template_config.toc_depth,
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

        if template_config.header_includes:
            metadata["header-includes"] = template_config.header_includes

        if thesis.references:
            metadata["nocite"] = '"@*"'

        # Build metadata string
        metadata_lines = ["---"]

        for key, value in metadata.items():
            # Special-case `header-includes` so LaTeX lines are embedded verbatim as a YAML literal
            if key == "header-includes" and isinstance(value, list):
                metadata_lines.append(f"{key}:")
                metadata_lines.append("  - |")
                metadata_lines.append("    ```{=latex}")
                for item in value:
                    for line in str(item).splitlines():
                        metadata_lines.append("    " + line)
                metadata_lines.append("    ```")
                continue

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

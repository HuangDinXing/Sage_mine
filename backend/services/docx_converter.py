import contextlib
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path

import pypandoc

from config.pdf_template import ConfigManager, TemplateFactory
from models.thesis import Thesis
from services.base_service import BaseService
from services.bibtex_generator import BibTeXGenerator
from services.markdown_formatter import MarkdownFormatter


class DefaultCaptionPrefixes:
    FIGURE = "Figure"
    TABLE = "Table"
    EQUATION = "Equation"


class DocxPandocArgsBuilder:
    def __init__(self, config_manager: ConfigManager) -> None:
        self.config_manager = config_manager
        self.docx_template_dir = Path("/app/config/docx_templates")

    def build_args(
        self,
        thesis: Thesis,
        template_name: str,
        bibliography_file: str | None = None,
    ) -> list[str]:
        return (
            PandocArgsChain()
            .add_base_args()
            .add_docx_format(self._get_docx_template_path(template_name))
            .add_bibliography(bibliography_file, self._get_csl_file(thesis))
            .add_crossref_if_needed(thesis, self.config_manager)
            .add_section_numbering_if_enabled(template_name)
            .build()
        )

    def _get_docx_template_path(self, template_name: str) -> Path:
        return self.docx_template_dir / f"{template_name}_template.docx"

    def _get_csl_file(self, thesis: Thesis) -> str:
        csl_style = (
            getattr(thesis.format_settings, "csl_style", None)
            if thesis.format_settings
            else None
        )
        return self.config_manager.get_csl_file(
            csl_style or self.config_manager.default_csl_style,
        )


class PandocArgsChain:
    def __init__(self):
        self.args = []

    def add_base_args(self):
        self.args.extend(["--standalone", "--citeproc", "--filter", "pandoc-crossref"])
        return self

    def add_docx_format(self, template_path: Path):
        if template_path.exists():
            # 使用絕對路徑確保 pandoc 能正確找到模板文件
            self.args.extend(["--reference-doc", str(template_path.resolve())])
        # 移除 -t docx 參數，因為 pypandoc.convert_text 的 to 參數已經指定格式
        # self.args.extend(["-t", "docx"])
        return self

    def add_bibliography(self, bibliography_file: str | None, csl_file: str):
        if bibliography_file:
            # 確保書目文件使用絕對路徑
            bib_path = (
                Path(bibliography_file).resolve()
                if not os.path.isabs(bibliography_file)
                else bibliography_file
            )
            self.args.extend(["--bibliography", str(bib_path)])
        # 確保 CSL 文件使用絕對路徑
        csl_path = Path(csl_file).resolve() if not os.path.isabs(csl_file) else csl_file
        self.args.extend(["--csl", str(csl_path)])
        return self

    def add_crossref_if_needed(self, thesis: Thesis, config_manager: ConfigManager):
        if not (hasattr(thesis, "content") and thesis.content):
            return self

        prefixes = self._get_caption_prefixes(thesis)
        crossref_config = config_manager.create_crossref_config(**prefixes)

        for key, value in crossref_config.to_variables().items():
            formatted_value = (
                str(value).lower() if isinstance(value, bool) else str(value)
            )
            self.args.extend(["-M", f"{key}={formatted_value}"])
        return self

    def add_section_numbering_if_enabled(self, template_name: str):
        template_config = TemplateFactory.create_template(template_name)
        if template_config.enable_section_numbering:
            self.args.append("--number-sections")
        return self

    def build(self) -> list[str]:
        return self.args

    def _get_caption_prefixes(self, thesis: Thesis) -> dict[str, str]:
        defaults = {
            "figure_prefix": DefaultCaptionPrefixes.FIGURE,
            "table_prefix": DefaultCaptionPrefixes.TABLE,
            "equation_prefix": DefaultCaptionPrefixes.EQUATION,
        }

        if not thesis.format_settings:
            return defaults

        return {
            key: getattr(thesis.format_settings, attr, default)
            for (key, attr, default) in [
                ("figure_prefix", "figure_caption_prefix", defaults["figure_prefix"]),
                ("table_prefix", "table_caption_prefix", defaults["table_prefix"]),
                ("equation_prefix", "equation_prefix", defaults["equation_prefix"]),
            ]
        }


class DocxMetadataBuilder:
    def build_metadata(self, thesis: Thesis, template_name: str) -> str:
        metadata_lines = ["---"]

        self._add_basic_metadata(metadata_lines, thesis)
        self._add_toc_metadata_if_enabled(metadata_lines, template_name)
        self._add_references_metadata_if_exists(metadata_lines, thesis)

        metadata_lines.extend(["---", ""])
        return "\n".join(metadata_lines)

    def _add_basic_metadata(self, metadata_lines: list[str], thesis: Thesis) -> None:
        self._add_title_if_exists(metadata_lines, thesis)
        self._add_authors_if_exists(metadata_lines, thesis)
        self._add_current_date(metadata_lines)

    def _add_title_if_exists(self, metadata_lines: list[str], thesis: Thesis) -> None:
        if not thesis.title:
            return
        safe_title = thesis.title.replace('"', '\\"')
        metadata_lines.append(f'title: "{safe_title}"')

    def _add_authors_if_exists(self, metadata_lines: list[str], thesis: Thesis) -> None:
        if not hasattr(thesis, "authors") or not thesis.authors:
            return

        authors = [author.name for author in thesis.authors]
        if len(authors) == 1:
            safe_author = authors[0].replace('"', '\\"')
            metadata_lines.append(f'author: "{safe_author}"')
        else:
            safe_authors = [
                f'"{author.replace(chr(34), chr(92)+chr(34))}"' for author in authors
            ]
            author_list = ", ".join(safe_authors)
            metadata_lines.append(f"author: [{author_list}]")

    def _add_current_date(self, metadata_lines: list[str]) -> None:
        current_date = datetime.now().strftime("%Y-%m-%d")
        metadata_lines.append(f'date: "{current_date}"')

    def _add_toc_metadata_if_enabled(
        self, metadata_lines: list[str], template_name: str,
    ) -> None:
        template_config = TemplateFactory.create_template(template_name)
        if not template_config.enable_toc:
            return
        metadata_lines.append("toc: true")
        metadata_lines.append(f"toc-depth: {template_config.toc_depth}")
        metadata_lines.append('toc-title: "目錄"')

    def _add_references_metadata_if_exists(
        self, metadata_lines: list[str], thesis: Thesis,
    ) -> None:
        if hasattr(thesis, "references") and thesis.references:
            metadata_lines.append('nocite: "@*"')

    def _resolve_caption_prefixes(self, thesis: Thesis) -> dict[str, str]:
        defaults = {
            "figure_prefix": DefaultCaptionPrefixes.FIGURE,
            "table_prefix": DefaultCaptionPrefixes.TABLE,
            "equation_prefix": DefaultCaptionPrefixes.EQUATION,
        }

        if not thesis.format_settings:
            return defaults

        return {
            "figure_prefix": thesis.format_settings.figure_caption_prefix
            or defaults["figure_prefix"],
            "table_prefix": thesis.format_settings.table_caption_prefix
            or defaults["table_prefix"],
            "equation_prefix": thesis.format_settings.equation_prefix
            or defaults["equation_prefix"],
        }


class DocxConverter(BaseService):
    def __init__(self) -> None:
        super().__init__()
        self.formatter = MarkdownFormatter()
        self.config_manager = ConfigManager()
        self.args_builder = DocxPandocArgsBuilder(self.config_manager)
        self.metadata_builder = DocxMetadataBuilder()
        self.bibtex_generator = BibTeXGenerator()
        self._temp_bibtex_files: list[str] = []

    def convert_to_docx(self, thesis: Thesis, debug: bool = False) -> tuple[bytes, str]:
        self._validate_thesis_content(thesis)
        template_name = self._resolve_template_name(thesis)

        try:
            self._validate_docx_template(template_name)
            bibliography_file = self._setup_bibliography_from_database(thesis, debug)
            complete_content = self._prepare_complete_content(thesis, template_name)

            return self._convert_via_pandoc(
                complete_content, thesis, template_name, bibliography_file, debug,
            )
        finally:
            self._cleanup_temp_bibtex_files()

    def _validate_thesis_content(self, thesis: Thesis) -> None:
        if not thesis.content:
            msg = "論文內容不能為空"
            raise ValueError(msg)

    def _validate_docx_template(self, template_name: str) -> None:
        template_path = self.args_builder._get_docx_template_path(template_name)
        if not template_path.exists():
            msg = f"DOCX 模板檔案不存在: {template_path}"
            raise FileNotFoundError(msg)

    def _prepare_complete_content(self, thesis: Thesis, template_name: str) -> str:
        formatted_content = self.formatter.format_thesis_content(thesis.content)
        formatted_content = self._append_references_section(formatted_content)
        metadata = self.metadata_builder.build_metadata(thesis, template_name)
        return metadata + formatted_content

    def _convert_via_pandoc(
        self,
        content: str,
        thesis: Thesis,
        template_name: str,
        bibliography_file: str | None = None,
        debug: bool = False,
    ) -> tuple[bytes, str]:
        temp_output_path = None

        try:
            self._setup_debug_settings(thesis, debug)
            args = self.args_builder.build_args(
                thesis, template_name, bibliography_file,
            )

            if debug:
                self._debug_output(args, content, template_name)

            temp_output_path = self._generate_temp_docx_path(thesis)
            # 確保輸出路徑是絕對路徑
            temp_output_path = os.path.abspath(temp_output_path)
            os.makedirs(os.path.dirname(temp_output_path), exist_ok=True)

            extra_args, filters = self._split_pandoc_args(args)

            if debug:
                print(f"pypandoc 額外參數: {extra_args}")
                print(f"pypandoc 過濾器: {filters}")

            pypandoc.convert_text(
                content,
                "docx",
                format="markdown",
                outputfile=temp_output_path,
                extra_args=extra_args,
                filters=filters if filters else None,
            )

            self._validate_output_file_exists(temp_output_path)
            file_content = self._read_file_content(temp_output_path)
            filename = self._generate_filename(thesis)

            return file_content, filename

        except Exception as e:
            msg = f"pypandoc DOCX 轉換失敗: {e}"
            raise Exception(msg)
        finally:
            self._cleanup_temp_file(temp_output_path)

    def _split_pandoc_args(self, args: list[str]) -> tuple[list[str], list[str]]:
        extra_args = []
        filters = []
        i = 0

        while i < len(args):
            if args[i] == "--filter" and i + 1 < len(args):
                filters.append(args[i + 1])
                i += 2
            elif args[i] == "--filter":
                # 跳過沒有值的 --filter 參數
                i += 1
            else:
                # 保留所有其他參數，包括 -t docx（如果存在的話）
                extra_args.append(args[i])
                i += 1

        return extra_args, filters

    def _validate_output_file_exists(self, temp_output_path: str) -> None:
        if not os.path.exists(temp_output_path):
            msg = f"轉換失敗：輸出檔案 {temp_output_path} 未生成"
            raise Exception(msg)

    def _read_file_content(self, temp_output_path: str) -> bytes:
        with open(temp_output_path, "rb") as f:
            return f.read()

    def _cleanup_temp_file(self, temp_output_path: str | None) -> None:
        if temp_output_path and os.path.exists(temp_output_path):
            with contextlib.suppress(Exception):
                os.unlink(temp_output_path)

    def _generate_temp_docx_path(self, thesis: Thesis) -> str:
        temp_dir = tempfile.gettempdir()
        title_part = thesis.title[:20] if thesis.title else "untitled"
        filename = f"thesis_{thesis.id}_{title_part}.docx"
        filename = "".join(
            c for c in filename if c.isalnum() or c in (" ", ".", "_", "-")
        ).rstrip()
        return os.path.join(temp_dir, filename)

    def _setup_debug_settings(self, thesis: Thesis, debug: bool = False) -> None:
        log_filename = f"pandoc_docx_conversion_{thesis.id}.log"
        log_path = str(Path("/tmp") / log_filename)
        self.config_manager.pandoc_config.log_file = log_path
        self.config_manager.pandoc_config.verbose = debug
        self.config_manager.pandoc_config.fail_if_warnings = debug

    def _debug_output(self, args: list[str], content: str, template_name: str) -> None:
        template_path = self.args_builder._get_docx_template_path(template_name)
        print(f"DOCX 模板: {template_path}")
        print(f"模板存在: {template_path.exists()}")
        print(f"Pandoc 參數: {args}")
        print(f"日誌檔案: {self.config_manager.pandoc_config.log_file}")
        print(f"詳細模式: {self.config_manager.pandoc_config.verbose}")
        print(f"警告失敗: {self.config_manager.pandoc_config.fail_if_warnings}")
        print("Markdown 內容預覽:")
        print("-" * 50)
        preview_content = content[:1000] + "..." if len(content) > 1000 else content
        print(preview_content)
        print("-" * 50)

    def _resolve_template_name(self, thesis: Thesis) -> str:
        if not thesis.format_settings or not thesis.format_settings.template_name:
            return "thesis"

        template_name = thesis.format_settings.template_name
        available_templates = TemplateFactory.get_available_templates()

        if template_name not in available_templates:
            print(f"警告：模板 '{template_name}' 不存在，使用默認模板 'thesis'")
            return "thesis"

        return template_name

    def _append_references_section(self, content: str) -> str:
        return content.rstrip() + "\n\n# 參考文獻\n\n"

    def _generate_filename(self, thesis: Thesis) -> str:
        if not thesis.title:
            return f"thesis_{thesis.id}.docx"

        safe_title = re.sub(r'[<>:"/\\|?*]', "_", thesis.title[:30])
        safe_title = safe_title.strip()

        return f"{safe_title}.docx" if safe_title else f"thesis_{thesis.id}.docx"

    def _setup_bibliography_from_database(
        self, thesis: Thesis, debug: bool = False,
    ) -> str | None:
        try:
            if not hasattr(thesis, "references") or not thesis.references:
                if debug:
                    print("論文沒有參考文獻資料")
                return None

            bibtex_path = self.bibtex_generator.generate_bibtex_from_thesis(
                thesis, debug,
            )
            self._temp_bibtex_files.append(bibtex_path)

            if debug:
                print(f"從資料庫自動生成 BibTeX 檔案: {bibtex_path}")
                print(f"包含 {len(thesis.references)} 個參考文獻")

            return bibtex_path

        except Exception as e:
            if debug:
                print(f"從資料庫獲取參考文獻失敗: {e}")
            return None

    def _cleanup_temp_bibtex_files(self) -> None:
        self.bibtex_generator.cleanup_temp_files(self._temp_bibtex_files)
        self._temp_bibtex_files.clear()

import os
import uuid
from pathlib import Path
from typing import Dict, List, Optional

import pypandoc

from config.pdf_template import ConfigManager, TemplateConfig, TemplateFactory
from models.base import Thesis
from services.base_service import BaseService
from services.bibtex_generator import BibTeXGenerator
from services.markdown_formatter import MarkdownFormatter


class PandocArgsBuilder:
    """Pandoc 參數建構器"""

    def __init__(self, config_manager: ConfigManager) -> None:
        self.config_manager = config_manager

    def build_args(
        self,
        thesis: Thesis,
        template_name: str,
        bibliography_file: Optional[str] = None,
    ) -> List[str]:
        """構建 Pandoc 參數"""
        template_config = TemplateFactory.create_template(template_name)
        args = self.config_manager.pandoc_config.get_base_args()

        self._add_format_specific_args(args, template_config)
        self._add_bibliography_args(args, thesis, bibliography_file)
        self._add_template_variables(args, template_config)
        self._add_crossref_variables(args, thesis)
        self._add_section_numbering_args(args, template_config)

        return args

    def _add_format_specific_args(
        self, args: List[str], template_config: TemplateConfig
    ) -> None:
        """添加格式特定參數"""
        args.extend(["--pdf-engine", "xelatex"])
        if template_config.enable_toc:
            args.extend(
                [
                    "--table-of-contents",
                    "--toc-depth",
                    str(template_config.toc_depth),
                ]
            )

    def _add_bibliography_args(
        self, args: List[str], thesis: Thesis, bibliography_file: Optional[str]
    ) -> None:
        """添加參考文獻參數"""
        if bibliography_file:
            args.extend(["--bibliography", bibliography_file])

        csl_style = self._resolve_csl_style(thesis)
        csl_file = self.config_manager.get_csl_file(csl_style)
        args.extend(["--csl", csl_file])

    def _add_template_variables(
        self, args: List[str], template_config: TemplateConfig
    ) -> None:
        """添加模板變數"""
        variables = template_config.to_pandoc_variables()
        for key, value in variables.items():
            if isinstance(value, bool):
                args.extend(["-V", f"{key}:{str(value).lower()}"])
            elif isinstance(value, list):
                for item in value:
                    args.extend(["-V", f"{key}:{item}"])
            else:
                args.extend(["-V", f"{key}:{value}"])

    def _add_crossref_variables(self, args: List[str], thesis: Thesis) -> None:
        """添加交叉引用變數"""
        prefixes = self._resolve_caption_prefixes(thesis)

        # 使用 -M 參數添加交叉引用變數，適合 DOCX 格式
        args.extend(["-M", f"figureTitle={prefixes['figure_prefix']}"])
        args.extend(["-M", f"tableTitle={prefixes['table_prefix']}"])
        args.extend(["-M", f"figPrefix={prefixes['figure_prefix']}"])
        args.extend(["-M", f"tblPrefix={prefixes['table_prefix']}"])
        args.extend(["-M", f"eqnPrefix={prefixes['equation_prefix']}"])

    def _add_section_numbering_args(
        self, args: List[str], template_config: TemplateConfig
    ) -> None:
        """添加章節編號參數"""
        if template_config.enable_section_numbering:
            args.append("--number-sections")

    def _resolve_csl_style(self, thesis: Thesis) -> str:
        """解析 CSL 樣式"""
        if thesis.format_settings and thesis.format_settings.csl_style:
            return thesis.format_settings.csl_style
        return self.config_manager.default_csl_style

    def _resolve_caption_prefixes(self, thesis: Thesis) -> Dict[str, str]:
        """解析標題前綴"""
        defaults = {
            "figure_prefix": "圖",
            "table_prefix": "表",
            "equation_prefix": "公式",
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


class MetadataBuilder:
    """元數據建構器"""

    def build_metadata(self, thesis: Thesis, template_name: str) -> str:
        """構建 YAML 元數據"""
        template_config = TemplateFactory.create_template(template_name)
        metadata_lines = ["---"]

        self._add_basic_metadata(metadata_lines, thesis)
        self._add_template_metadata(metadata_lines, template_config)
        self._add_crossref_metadata(metadata_lines, thesis)
        self._add_bibliography_metadata(metadata_lines, thesis)

        metadata_lines.extend(["---", ""])
        return "\n".join(metadata_lines)

    def _add_basic_metadata(self, metadata_lines: List[str], thesis: Thesis) -> None:
        """添加基本元數據"""
        if thesis.title:
            # 確保標題能正確處理中文字符
            safe_title = thesis.title.replace('"', '\\"')
            metadata_lines.append(f'title: "{safe_title}"')

        if hasattr(thesis, "authors") and thesis.authors:
            authors = [author.name for author in thesis.authors]
            if len(authors) == 1:
                safe_author = authors[0].replace('"', '\\"')
                metadata_lines.append(f'author: "{safe_author}"')
            else:
                safe_authors = [
                    f'"{a.replace(chr(34), chr(92)+chr(34))}"' for a in authors
                ]
                author_list = ", ".join(safe_authors)
                metadata_lines.append(f"author: [{author_list}]")

    def _add_template_metadata(
        self,
        metadata_lines: List[str],
        template_config: TemplateConfig,
    ) -> None:
        """添加模板元數據"""
        variables = template_config.to_pandoc_variables()

        for key, value in variables.items():
            if isinstance(value, bool):
                metadata_lines.append(f"{key}: {str(value).lower()}")
            elif isinstance(value, list):
                if len(value) == 1:
                    metadata_lines.append(f"{key}: {value[0]}")
                else:
                    metadata_lines.append(f"{key}:")
                    for item in value:
                        metadata_lines.append(f"  - {item}")
            else:
                metadata_lines.append(f"{key}: {value}")

        # 添加 PDF 特定的元數據
        self._add_pdf_metadata(metadata_lines, template_config)

    def _add_pdf_metadata(
        self, metadata_lines: List[str], template_config: TemplateConfig
    ) -> None:
        """添加 PDF 特定元數據"""
        # LaTeX header-includes
        if template_config.header_includes:
            metadata_lines.append("header-includes:")
            for include in template_config.header_includes:
                metadata_lines.append(f"  - {include}")

    def _add_crossref_metadata(self, metadata_lines: List[str], thesis: Thesis) -> None:
        """添加交叉引用元數據"""
        config_manager = ConfigManager()
        prefixes = self._resolve_caption_prefixes(thesis)
        crossref_config = config_manager.create_crossref_config(**prefixes)

        for key, value in crossref_config.to_variables().items():
            if isinstance(value, bool):
                metadata_lines.append(f"{key}: {str(value).lower()}")
            else:
                metadata_lines.append(f"{key}: {value}")

    def _add_bibliography_metadata(
        self, metadata_lines: List[str], thesis: Thesis
    ) -> None:
        """添加參考文獻元數據"""
        if hasattr(thesis, "references") and thesis.references:
            metadata_lines.append('nocite: "@*"')

    def _resolve_caption_prefixes(self, thesis: Thesis) -> Dict[str, str]:
        """解析標題前綴"""
        defaults = {
            "figure_prefix": "圖",
            "table_prefix": "表",
            "equation_prefix": "公式",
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


class PdfConverter(BaseService):
    """論文pdf轉換器服務"""

    def __init__(self) -> None:
        super().__init__()
        self.pdf_dir = Path("/app/files/pdfs")
        self.pdf_dir.mkdir(parents=True, exist_ok=True)

        self.formatter = MarkdownFormatter()
        self.config_manager = ConfigManager()
        self.args_builder = PandocArgsBuilder(self.config_manager)
        self.metadata_builder = MetadataBuilder()
        self.bibtex_generator = BibTeXGenerator()
        self._temp_bibtex_files: List[str] = []

    def convert_to_pdf(
        self, thesis: Thesis, output_path: Optional[str] = None, debug: bool = False
    ) -> str:
        """轉換為 PDF 格式"""
        self._validate_thesis_content(thesis)

        output_path = output_path or self._generate_temp_pdf_path(thesis)
        template_name = self._resolve_template_name(thesis)

        try:
            bibliography_file = self._setup_bibliography_from_database(thesis, debug)
            complete_content = self._prepare_complete_content(thesis, template_name)
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            return self._convert_via_pandoc(
                complete_content,
                output_path,
                thesis,
                template_name,
                bibliography_file,
                debug,
            )
        finally:
            self._cleanup_temp_bibtex_files()

    def _validate_thesis_content(self, thesis: Thesis) -> None:
        """驗證論文內容"""
        if not thesis.content:
            raise ValueError("論文內容不能為空")

    def _prepare_complete_content(self, thesis: Thesis, template_name: str) -> str:
        """準備完整的文檔內容"""
        formatted_content = self.formatter.format_thesis_content(thesis.content)
        formatted_content = self._append_references_section(formatted_content)
        metadata = self.metadata_builder.build_metadata(thesis, template_name)
        return metadata + formatted_content

    def _convert_via_pandoc(
        self,
        content: str,
        output_path: str,
        thesis: Thesis,
        template_name: str,
        bibliography_file: Optional[str] = None,
        debug: bool = False,
    ) -> str:
        """使用 pypandoc 進行轉換"""
        try:
            # 自動設定調試相關參數
            self._setup_debug_settings(thesis, debug)

            args = self.args_builder.build_args(
                thesis, template_name, bibliography_file
            )

            if debug:
                self._debug_output(args, output_path, content)

            # 簡化參數處理 - 直接使用 args 作為 extra_args，單獨處理 filters
            extra_args = []
            filters = []

            # 簡化的參數分離
            i = 0
            while i < len(args):
                if args[i] == "--filter" and i + 1 < len(args):
                    filters.append(args[i + 1])
                    i += 2  # 跳過 filter 名稱
                elif args[i] == "--filter":
                    i += 1  # 跳過沒有值的 filter
                else:
                    extra_args.append(args[i])
                    i += 1

            # 確保輸出目錄存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            if debug:
                print(f"pypandoc 額外參數: {extra_args}")
                print(f"pypandoc 過濾器: {filters}")

            # 使用 pypandoc 進行轉換
            pypandoc.convert_text(
                content,
                "pdf",
                format="markdown",
                outputfile=output_path,
                extra_args=extra_args,
                filters=filters if filters else None,
            )

            if not os.path.exists(output_path):
                raise Exception(f"轉換失敗：輸出檔案 {output_path} 未生成")

            return output_path

        except Exception as e:
            raise Exception(f"pypandoc 轉換失敗: {e}")

    def _setup_debug_settings(self, thesis: Thesis, debug: bool = False) -> None:
        """自動設定調試相關參數"""
        # 自動設定基於 thesis id 的 log_file
        log_filename = f"pandoc_conversion_{thesis.id}.log"
        log_path = str(Path("/tmp") / log_filename)
        self.config_manager.pandoc_config.log_file = log_path

        # 在 debug 模式下自動啟用 verbose 和 fail_if_warnings
        if debug:
            self.config_manager.pandoc_config.verbose = True
            self.config_manager.pandoc_config.fail_if_warnings = True
        else:
            # 非調試模式下設定為預設值
            self.config_manager.pandoc_config.verbose = False
            self.config_manager.pandoc_config.fail_if_warnings = False

    def _debug_output(self, args: List[str], output_path: str, content: str) -> None:
        """調試輸出"""
        print(f"Pandoc 參數: {args}")
        print(f"輸出路徑: {output_path}")
        print(f"日誌檔案: {self.config_manager.pandoc_config.log_file}")
        print(f"詳細模式: {self.config_manager.pandoc_config.verbose}")
        print(f"警告失敗: {self.config_manager.pandoc_config.fail_if_warnings}")
        print("Markdown 內容預覽:")
        print("-" * 50)
        print(content[:1000] + "..." if len(content) > 1000 else content)
        print("-" * 50)

    def _resolve_template_name(self, thesis: Thesis) -> str:
        """解析模板名稱"""
        if thesis.format_settings and thesis.format_settings.template_name:
            template_name = thesis.format_settings.template_name
        else:
            template_name = "thesis"

        available_templates = TemplateFactory.get_available_templates()
        if template_name not in available_templates:
            print(f"警告：模板 '{template_name}' 不存在，使用默認模板 'thesis'")
            return "thesis"

        return template_name

    def _append_references_section(self, content: str) -> str:
        """添加參考文獻段落"""
        return content.rstrip() + "\n\n# 參考文獻\n\n"

    def generate_relative_pdf_path(self, thesis: Thesis) -> str:
        """生成PDF檔案的相對路徑（相對於專案根目錄）"""
        filename = f"thesis_{thesis.id}_{uuid.uuid4().hex[:8]}.pdf"
        return f"files/pdfs/{filename}"

    def get_absolute_path(self, relative_path: str) -> str:
        """將相對路徑轉換為絕對路徑"""
        if relative_path.startswith("/"):
            return relative_path
        return str(Path("/app") / relative_path)

    def delete_pdf_file(self, pdf_path: str) -> bool:
        if not pdf_path:
            return False

        try:
            abs_path = self.get_absolute_path(pdf_path)
            if os.path.exists(abs_path):
                os.remove(abs_path)
                return True
            return False
        except Exception as e:
            print(f"刪除PDF檔案失敗: {e}")
            return False

    def _generate_temp_pdf_path(self, thesis: Thesis) -> str:
        temp_dir = "/app"
        title_part = thesis.title[:20] if thesis.title else "untitled"
        filename = f"thesis_{thesis.id}_{title_part}.pdf"
        filename = "".join(
            c for c in filename if c.isalnum() or c in (" ", ".", "_", "-")
        ).rstrip()
        return os.path.join(temp_dir, filename)

    # === 參考文獻處理方法 ===
    def _setup_bibliography_from_database(
        self, thesis: Thesis, debug: bool = False
    ) -> Optional[str]:
        """從資料庫設定參考文獻"""
        try:
            if not hasattr(thesis, "references") or not thesis.references:
                if debug:
                    print("論文沒有參考文獻資料")
                return None

            bibtex_path = self.bibtex_generator.generate_bibtex_from_thesis(
                thesis, debug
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
        """清理臨時 BibTeX 檔案"""
        self.bibtex_generator.cleanup_temp_files(self._temp_bibtex_files)
        self._temp_bibtex_files.clear()

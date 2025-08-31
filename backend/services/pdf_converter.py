import os
import re
import uuid
from pathlib import Path

import pypandoc

from config.pdf_template import ConfigManager, TemplateConfig, TemplateFactory
from models import Thesis
from services.base_service import BaseService
from services.bibtex_generator import BibTeXGenerator
from services.formatter.latex_formatter import LaTeXFormatter
from services.markdown_formatter import MarkdownFormatter


class LaTeXErrorParser:
    """解析 LaTeX 編譯錯誤日誌"""

    def __init__(self):
        # 常見的 LaTeX 錯誤模式
        self.error_patterns = [
            (r"! (.+)", "LaTeX Error"),
            (r"Error: (.+)", "Compilation Error"),
            (r"Undefined control sequence (.+)", "Undefined Command"),
            (r"Missing (.+)", "Missing Element"),
            (r"Extra (.+)", "Extra Element"),
            (r"Package (.+) Error: (.+)", "Package Error"),
            (r"File (.+) not found", "File Not Found"),
            (r"! Emergency stop", "Emergency Stop"),
            # 數學公式相關錯誤
            (r"Missing \$ inserted", "Math Mode Error"),
            (r"Display math should end with \$\$", "Math Display Error"),
            (r"Bad math environment delimiter", "Math Delimiter Error"),
            (r"Math formula deleted: (.+)", "Invalid Math Formula"),
            (r"Undefined control sequence in math mode", "Math Command Error"),
        ]

    def parse_latex_log(self, log_file_path: str) -> dict[str, any]:
        """解析 LaTeX 日誌檔案"""
        if not os.path.exists(log_file_path):
            return {"errors": [], "warnings": [], "summary": "日誌檔案不存在"}

        try:
            with open(log_file_path, encoding="utf-8", errors="ignore") as f:
                log_content = f.read()
        except Exception as e:
            return {"errors": [], "warnings": [], "summary": f"讀取日誌檔案失敗: {e}"}

        errors = self._extract_errors(log_content)
        warnings = self._extract_warnings(log_content)
        summary = self._generate_summary(errors, warnings, log_content)

        return {
            "errors": errors,
            "warnings": warnings,
            "summary": summary,
            "full_log": log_content,
        }

    def _extract_errors(self, log_content: str) -> list[dict[str, str]]:
        """提取錯誤信息"""
        errors = []
        lines = log_content.split("\n")

        for i, line in enumerate(lines):
            for pattern, error_type in self.error_patterns:
                match = re.search(pattern, line)
                if match:
                    error_info = {
                        "line_number": i + 1,
                        "type": error_type,
                        "message": match.group(1) if match.groups() else line.strip(),
                        "context": self._get_context(lines, i, 2),
                    }
                    errors.append(error_info)
                    break

        return errors

    def _extract_warnings(self, log_content: str) -> list[dict[str, str]]:
        """提取警告信息"""
        warnings = []
        warning_patterns = [
            r"Warning: (.+)",
            r"LaTeX Warning: (.+)",
            r"Package .+ Warning: (.+)",
        ]

        lines = log_content.split("\n")
        for i, line in enumerate(lines):
            for pattern in warning_patterns:
                match = re.search(pattern, line)
                if match:
                    warning_info = {
                        "line_number": i + 1,
                        "message": match.group(1),
                        "context": self._get_context(lines, i, 1),
                    }
                    warnings.append(warning_info)
                    break

        return warnings

    def _get_context(self, lines: list[str], center: int, radius: int) -> list[str]:
        """獲取錯誤周圍的上下文"""
        start = max(0, center - radius)
        end = min(len(lines), center + radius + 1)
        return lines[start:end]

    def _generate_summary(
        self, errors: list[dict], warnings: list[dict], log_content: str,
    ) -> str:
        """生成錯誤摘要"""
        summary_parts = []

        if errors:
            summary_parts.append(f"發現 {len(errors)} 個錯誤")
            # 列出最常見的錯誤類型
            error_types = {}
            for error in errors:
                error_type = error["type"]
                error_types[error_type] = error_types.get(error_type, 0) + 1

            common_errors = sorted(
                error_types.items(), key=lambda x: x[1], reverse=True,
            )[:3]
            for error_type, count in common_errors:
                summary_parts.append(f"  - {error_type}: {count} 次")

        if warnings:
            summary_parts.append(f"發現 {len(warnings)} 個警告")

        # 檢查是否成功生成 PDF
        if "Output written on" in log_content:
            summary_parts.append("PDF 檔案已成功生成（儘管有錯誤/警告）")
        elif errors:
            summary_parts.append("編譯失敗，未能生成 PDF 檔案")

        return "\n".join(summary_parts) if summary_parts else "編譯過程正常"


class PandocArgsBuilder:
    """Pandoc 參數建構器"""

    def __init__(self, config_manager: ConfigManager) -> None:
        self.config_manager = config_manager

    def build_args(
        self,
        thesis: Thesis,
        template_name: str,
        bibliography_file: str | None = None,
        lenient_mode: bool = False,
    ) -> list[str]:
        """構建 Pandoc 參數"""
        template_config = TemplateFactory.create_template(template_name)
        args = self.config_manager.pandoc_config.get_base_args()

        self._add_format_specific_args(args, template_config, lenient_mode)
        self._add_bibliography_args(args, thesis, bibliography_file)
        self._add_template_variables(args, template_config)
        self._add_crossref_variables(args, thesis)
        self._add_section_numbering_args(args, template_config)

        return args

    def _add_format_specific_args(
        self,
        args: list[str],
        template_config: TemplateConfig,
        lenient_mode: bool = False,
    ) -> None:
        """添加格式特定參數"""
        args.extend(["--pdf-engine", "xelatex"])

        # 添加寬鬆編譯模式的 LaTeX 引擎選項
        if lenient_mode:
            # nonstopmode: 遇到錯誤時不停止，嘗試繼續編譯
            args.extend(["--pdf-engine-opt", "-interaction=nonstopmode"])
            # 允許更多的錯誤嘗試
            args.extend(["--pdf-engine-opt", "-max-print-line=1000"])
            args.extend(["--pdf-engine-opt", "-error-line=254"])
            # 保留中間檔案以便調試
            args.extend(["--pdf-engine-opt", "-recorder"])
            # 額外的寬鬆選項，用於處理數學公式錯誤
            args.extend(["--pdf-engine-opt", "-halt-on-error=0"])
            # 允許未定義的控制序列（對於數學公式錯誤很有用）
            args.extend(["--pdf-engine-opt", "-file-line-error-style"])
            # 忽略缺失的檔案
            args.extend(["--pdf-engine-opt", "-draftmode"])
            # 增加記憶體限制
            args.extend(["--pdf-engine-opt", "-extra-mem-top=10000000"])
            args.extend(["--pdf-engine-opt", "-extra-mem-bot=10000000"])
            # 允許更多的錯誤恢復
            args.extend(["--pdf-engine-opt", "-synctex=1"])  # 即使有錯誤也生成同步文件

        if template_config.enable_toc:
            args.extend(
                [
                    "--table-of-contents",
                    "--toc-depth",
                    str(template_config.toc_depth),
                ],
            )

    def _add_bibliography_args(
        self, args: list[str], thesis: Thesis, bibliography_file: str | None,
    ) -> None:
        """添加參考文獻參數"""
        if bibliography_file:
            args.extend(["--bibliography", bibliography_file])

        csl_style = self._resolve_csl_style(thesis)
        csl_file = self.config_manager.get_csl_file(csl_style)
        args.extend(["--csl", csl_file])

    def _add_template_variables(
        self, args: list[str], template_config: TemplateConfig,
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

    def _add_crossref_variables(self, args: list[str], thesis: Thesis) -> None:
        """添加交叉引用變數"""
        prefixes = self._resolve_caption_prefixes(thesis)

        # 使用 -M 參數添加交叉引用變數，適合 DOCX 格式
        args.extend(["-M", f"figureTitle={prefixes['figure_prefix']}"])
        args.extend(["-M", f"tableTitle={prefixes['table_prefix']}"])
        args.extend(["-M", f"figPrefix={prefixes['figure_prefix']}"])
        args.extend(["-M", f"tblPrefix={prefixes['table_prefix']}"])
        args.extend(["-M", f"eqnPrefix={prefixes['equation_prefix']}"])

    def _add_section_numbering_args(
        self, args: list[str], template_config: TemplateConfig,
    ) -> None:
        """添加章節編號參數"""
        if template_config.enable_section_numbering:
            args.append("--number-sections")

    def _resolve_csl_style(self, thesis: Thesis) -> str:
        """解析 CSL 樣式"""
        if thesis.format_settings and thesis.format_settings.csl_style:
            return thesis.format_settings.csl_style
        return self.config_manager.default_csl_style

    def _resolve_caption_prefixes(self, thesis: Thesis) -> dict[str, str]:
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

    def _add_basic_metadata(self, metadata_lines: list[str], thesis: Thesis) -> None:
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
        metadata_lines: list[str],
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
        self, metadata_lines: list[str], template_config: TemplateConfig,
    ) -> None:
        """添加 PDF 特定元數據"""
        # LaTeX header-includes
        if template_config.header_includes:
            metadata_lines.append("header-includes:")
            for include in template_config.header_includes:
                metadata_lines.append(f"  - {include}")

    def _add_crossref_metadata(self, metadata_lines: list[str], thesis: Thesis) -> None:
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
        self, metadata_lines: list[str], thesis: Thesis,
    ) -> None:
        """添加參考文獻元數據"""
        if hasattr(thesis, "references") and thesis.references:
            metadata_lines.append('nocite: "@*"')

    def _resolve_caption_prefixes(self, thesis: Thesis) -> dict[str, str]:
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
        self.latex_error_parser = LaTeXErrorParser()
        self._temp_bibtex_files: list[str] = []
        self._temp_files: list[str] = []  # 用於保存所有臨時檔案

    def convert_to_pdf(
        self,
        thesis: Thesis,
        output_path: str | None = None,
        debug: bool = False,
        lenient_mode: bool = True,
    ) -> str:
        """轉換為 PDF 格式，支援寬鬆模式"""
        self._validate_thesis_content(thesis)

        output_path = output_path or self._generate_temp_pdf_path(thesis)
        template_name = self._resolve_template_name(thesis)

        try:
            bibliography_file = self._setup_bibliography_from_database(thesis, debug)
            complete_content = self._prepare_complete_content(thesis, template_name)
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            # 首先嘗試正常模式
            if not lenient_mode:
                return self._convert_via_pandoc(
                    complete_content,
                    output_path,
                    thesis,
                    template_name,
                    bibliography_file,
                    debug,
                    lenient_mode=False,
                )

            # 使用容錯轉換策略
            return self._convert_with_fallback_strategy(
                complete_content,
                output_path,
                thesis,
                template_name,
                bibliography_file,
                debug,
            )
        finally:
            self._cleanup_temp_files()

    def _validate_thesis_content(self, thesis: Thesis) -> None:
        """驗證論文內容"""
        if not thesis.content:
            msg = "論文內容不能為空"
            raise ValueError(msg)

    def _prepare_complete_content(self, thesis: Thesis, template_name: str) -> str:
        """準備完整的文檔內容"""
        formatted_content = self.formatter.format_thesis_content(thesis.content)
        formatted_content = self._append_references_section(formatted_content)
        metadata = self.metadata_builder.build_metadata(thesis, template_name)
        return metadata + formatted_content

    def _convert_with_fallback_strategy(
        self,
        content: str,
        output_path: str,
        thesis: Thesis,
        template_name: str,
        bibliography_file: str | None = None,
        debug: bool = False,
    ) -> str:
        """使用容錯策略進行轉換"""
        conversion_strategies = [
            ("嚴格模式", False),
            ("寬鬆模式", True),
        ]

        last_error = None
        error_details = []

        for strategy_name, lenient_mode in conversion_strategies:
            try:
                if debug:
                    print(f"\n=== 嘗試 {strategy_name} ===")

                result = self._convert_via_pandoc(
                    content,
                    output_path,
                    thesis,
                    template_name,
                    bibliography_file,
                    debug,
                    lenient_mode=lenient_mode,
                )

                if debug:
                    print(f"{strategy_name} 轉換成功！")

                return result

            except Exception as e:
                last_error = e
                error_info = f"{strategy_name} 失敗: {e!s}"
                error_details.append(error_info)

                if debug:
                    print(f"{error_info}")

                    # 嘗試解析 LaTeX 錯誤日誌
                    log_file = self.config_manager.pandoc_config.log_file
                    if log_file and os.path.exists(log_file):
                        print("\n=== LaTeX 錯誤分析 ===")
                        error_analysis = self.latex_error_parser.parse_latex_log(
                            log_file,
                        )
                        print(f"錯誤摘要: {error_analysis['summary']}")

                        if error_analysis["errors"]:
                            print(f"詳細錯誤 ({len(error_analysis['errors'])} 個):")
                            for i, error in enumerate(
                                error_analysis["errors"][:5],
                            ):  # 只顯示前5個錯誤
                                print(f"  {i+1}. [{error['type']}] {error['message']}")

                continue

        # 所有策略都失敗，生成詳細的錯誤報告
        error_report = self._generate_error_report(error_details, thesis)
        msg = f"所有轉換策略都失敗了:\n{error_report}"
        raise Exception(msg)

    def _generate_error_report(self, error_details: list[str], thesis: Thesis) -> str:
        """生成詳細的錯誤報告"""
        report_lines = [
            "=== PDF 轉換失敗報告 ===",
            f"論文 ID: {thesis.id}",
            f"論文標題: {thesis.title}",
            "",
            "嘗試的轉換策略:",
        ]

        for i, error in enumerate(error_details, 1):
            report_lines.append(f"  {i}. {error}")

        # 添加 LaTeX 日誌分析
        log_file = self.config_manager.pandoc_config.log_file
        if log_file and os.path.exists(log_file):
            report_lines.extend(
                [
                    "",
                    "=== LaTeX 錯誤分析 ===",
                ],
            )

            try:
                error_analysis = self.latex_error_parser.parse_latex_log(log_file)
                report_lines.append(f"摘要: {error_analysis['summary']}")

                if error_analysis["errors"]:
                    report_lines.append("\n主要錯誤 (前3個):")
                    for i, error in enumerate(error_analysis["errors"][:3], 1):
                        report_lines.append(
                            f"  {i}. [{error['type']}] {error['message']}",
                        )
                        report_lines.append(
                            f"     位置: 日誌第 {error['line_number']} 行",
                        )

                if error_analysis["warnings"]:
                    report_lines.append(
                        f"\n警告數量: {len(error_analysis['warnings'])}",
                    )

            except Exception as e:
                report_lines.append(f"日誌分析失敗: {e}")

        report_lines.extend(
            [
                "",
                "=== 建議解決方案 ===",
                "1. 檢查論文內容中的特殊字符或 LaTeX 語法",
                "2. 確認所有引用的圖片和檔案都存在",
                "3. 檢查參考文獻格式是否正確",
                "4. 嘗試啟用調試模式 (debug=True) 獲取更多信息",
            ],
        )

        return "\n".join(report_lines)

    def _convert_via_pandoc(
        self,
        content: str,
        output_path: str,
        thesis: Thesis,
        template_name: str,
        bibliography_file: str | None = None,
        debug: bool = False,
        lenient_mode: bool = False,
    ) -> str:
        """使用 pypandoc 進行轉換"""
        try:
            # 自動設定調試相關參數
            self._setup_debug_settings(thesis, debug, lenient_mode)

            args = self.args_builder.build_args(
                thesis, template_name, bibliography_file, lenient_mode,
            )

            if debug:
                mode_str = "寬鬆模式" if lenient_mode else "嚴格模式"
                print(f"\n=== {mode_str} 轉換參數 ===")
                self._debug_output(args, output_path, content)

            # 保存中間檔案以便調試
            if debug or lenient_mode:
                self._save_intermediate_files(content, thesis, template_name)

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

            # 檢查轉換結果
            if not os.path.exists(output_path):
                # 嘗試從 LaTeX 日誌中找到更多信息
                log_analysis = self._analyze_conversion_failure(thesis)
                msg = f"轉換失敗：輸出檔案 {output_path} 未生成\n{log_analysis}"
                raise Exception(
                    msg,
                )

            # 在寬鬆模式下，即使有錯誤也要報告成功，但提供警告信息
            if lenient_mode and debug:
                self._report_lenient_mode_results(thesis)

            return output_path

        except Exception as e:
            # 增強錯誤信息
            enhanced_error = self._enhance_error_message(e, thesis, lenient_mode)
            raise Exception(enhanced_error)

    def _setup_debug_settings(
        self, thesis: Thesis, debug: bool = False, lenient_mode: bool = False,
    ) -> None:
        """自動設定調試相關參數"""
        # 自動設定基於 thesis id 的 log_file
        log_filename = f"pandoc_conversion_{thesis.id}.log"
        log_path = str(Path("/tmp") / log_filename)
        self.config_manager.pandoc_config.log_file = log_path

        # 在 debug 模式或寬鬆模式下自動啟用 verbose
        if debug or lenient_mode:
            self.config_manager.pandoc_config.verbose = True
            # 寬鬆模式下不要因為警告而失敗
            self.config_manager.pandoc_config.fail_if_warnings = (
                False if lenient_mode else debug
            )
        else:
            # 非調試模式下設定為預設值
            self.config_manager.pandoc_config.verbose = False
            self.config_manager.pandoc_config.fail_if_warnings = False

    def _debug_output(self, args: list[str], output_path: str, content: str) -> None:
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

    def _save_intermediate_files(
        self, content: str, thesis: Thesis, template_name: str,
    ) -> None:
        """保存中間檔案以便調試"""
        try:
            temp_dir = Path("/tmp") / f"pandoc_debug_{thesis.id}"
            temp_dir.mkdir(exist_ok=True)

            # 保存 Markdown 內容
            markdown_file = temp_dir / "content.md"
            with open(markdown_file, "w", encoding="utf-8") as f:
                f.write(content)
            self._temp_files.append(str(markdown_file))

            # 保存模板信息
            template_info_file = temp_dir / "template_info.txt"
            with open(template_info_file, "w", encoding="utf-8") as f:
                f.write(f"Template: {template_name}\n")
                f.write(f"Thesis ID: {thesis.id}\n")
                f.write(f"Title: {thesis.title}\n")
            self._temp_files.append(str(template_info_file))

            print(f"中間檔案已保存到: {temp_dir}")

        except Exception as e:
            print(f"保存中間檔案失敗: {e}")

    def _analyze_conversion_failure(self, thesis: Thesis) -> str:
        """分析轉換失敗的原因"""
        log_file = self.config_manager.pandoc_config.log_file
        if not log_file or not os.path.exists(log_file):
            return "無法找到 LaTeX 編譯日誌"

        try:
            error_analysis = self.latex_error_parser.parse_latex_log(log_file)
            return f"LaTeX 編譯分析: {error_analysis['summary']}"
        except Exception as e:
            return f"日誌分析失敗: {e}"

    def _report_lenient_mode_results(self, thesis: Thesis) -> None:
        """報告寬鬆模式的轉換結果"""
        log_file = self.config_manager.pandoc_config.log_file
        if log_file and os.path.exists(log_file):
            try:
                error_analysis = self.latex_error_parser.parse_latex_log(log_file)
                if error_analysis["errors"] or error_analysis["warnings"]:
                    print("\n=== 寬鬆模式轉換結果 ===")
                    print(f"摘要: {error_analysis['summary']}")
                    if error_analysis["errors"]:
                        print(f"忽略的錯誤: {len(error_analysis['errors'])} 個")
                    if error_analysis["warnings"]:
                        print(f"忽略的警告: {len(error_analysis['warnings'])} 個")
                    print("PDF 已生成，但可能存在格式問題")
            except Exception as e:
                print(f"無法分析寬鬆模式結果: {e}")

    def _enhance_error_message(
        self, original_error: Exception, thesis: Thesis, lenient_mode: bool,
    ) -> str:
        """增強錯誤訊息"""
        mode_str = "寬鬆模式" if lenient_mode else "嚴格模式"
        enhanced_msg = f"[{mode_str}] pypandoc 轉換失敗: {original_error!s}"

        # 添加日誌分析
        log_analysis = self._analyze_conversion_failure(thesis)
        if log_analysis != "無法找到 LaTeX 編譯日誌":
            enhanced_msg += f"\n\n{log_analysis}"

        return enhanced_msg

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
        self, thesis: Thesis, debug: bool = False,
    ) -> str | None:
        """從資料庫設定參考文獻"""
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

    def _cleanup_temp_files(self) -> None:
        """清理所有臨時檔案"""
        # 清理 BibTeX 檔案
        self.bibtex_generator.cleanup_temp_files(self._temp_bibtex_files)
        self._temp_bibtex_files.clear()

        # 清理其他臨時檔案
        for temp_file in self._temp_files:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
            except Exception as e:
                print(f"清理臨時檔案失敗 {temp_file}: {e}")
        self._temp_files.clear()

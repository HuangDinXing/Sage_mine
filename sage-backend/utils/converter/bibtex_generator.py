import tempfile
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Any, ClassVar

from models.thesis import Reference
from models.thesis.thesis import ThesisResponse
from utils.logging_config import get_logger

logger = get_logger(__name__)


class BibTeXGenerator:
    # 常數配置
    ESCAPE_MAPPINGS: ClassVar[dict[str, str]] = {
        "&": "\\&",
        "%": "\\%",
        "$": "\\$",
        "#": "\\#",
        "_": "\\_",
    }
    HEADER_LINES: ClassVar[list[str]] = [
        "% BibTeX bibliography file",
        "% Generated automatically from database",
        "% Encoding: UTF-8",
        "",
    ]

    def __init__(self) -> None:
        self.temp_dir = Path(tempfile.gettempdir())
        self._escape_mappings = self.ESCAPE_MAPPINGS

    def generate_bibtex_from_thesis(self, thesis: ThesisResponse) -> str | None:
        if not thesis.references:
            return None

        return self.generate_bibtex_file(thesis.references)

    def generate_bibtex_file(
        self,
        references: Sequence[Reference],
        output_path: str | None = None,
    ) -> str:
        """生成 BibTeX 檔案"""
        if not references:
            return self.__create_empty_bibtex_file()

        content = self.__generate_bibtex_content(references)
        output_path = output_path or self.__generate_temp_bibtex_path()

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        with Path(output_path).open("w", encoding="utf-8") as f:
            f.write(content)

        logger.info("bibtex_file_generated", output_path=output_path)

        return output_path

    def __generate_bibtex_content(
        self,
        references: Sequence[Reference],
    ) -> str:
        """生成 BibTeX 格式內容"""
        entries = []

        for i, ref in enumerate(references):
            try:
                entry = self.__convert_reference_to_bibtex(ref)
                entries.append(entry)
            except Exception as e:
                logger.exception(
                    "bibtex_reference_processing_failed", index=i + 1, error=str(e),
                )
                entries.append(self.__create_error_entry(i + 1, str(e)))

        header = self.HEADER_LINES

        return "\n".join(header + entries)

    def __convert_reference_to_bibtex(self, reference: Reference) -> str:
        """將參考文獻轉換為 BibTeX 條目"""
        cite_key, entry_type = self.__validate_reference(reference)
        field_mappings = self.__build_field_mappings(reference)
        return self.__assemble_bibtex_entry(cite_key, entry_type, field_mappings)

    def __validate_reference(self, reference: Reference) -> tuple[str, str]:
        """驗證參考文獻並返回 cite_key 和 entry_type"""
        cite_key = self.__validate_and_clean_cite_key(reference)
        entry_type = self.__validate_and_clean_entry_type(reference)
        return cite_key, entry_type

    def __build_field_mappings(self, reference: Reference) -> dict[str, Any]:
        """構建欄位映射"""
        return {
            "title": reference.title,
            "author": reference.author,
            "year": reference.year,
            "journal": reference.journal,
            "volume": reference.volume,
            "number": reference.number,
            "pages": reference.pages,
            "publisher": reference.publisher,
            "booktitle": reference.booktitle,
            "url": reference.url,
            "note": reference.note,
        }

    def __assemble_bibtex_entry(
        self,
        cite_key: str,
        entry_type: str,
        field_mappings: dict[str, Any],
    ) -> str:
        """組裝 BibTeX 條目"""
        entry_lines = [f"@{entry_type}{{{cite_key},"]

        # 添加非空欄位
        field_added = False
        for field_name, field_value in field_mappings.items():
            if not self.__is_empty_value(field_value):
                formatted_value = self.__format_field_value(field_value, field_name)
                entry_lines.append(f"  {field_name} = {formatted_value},")
                field_added = True

        # 確保至少有一個欄位
        if not field_added:
            entry_lines.append("  note = {Incomplete reference data},")

        # 移除最後一個逗號並結束
        entry_lines[-1] = entry_lines[-1].removesuffix(",")

        entry_lines.extend(["}", ""])
        return "\n".join(entry_lines)

    def __validate_and_clean_cite_key(self, reference: Reference) -> str:
        """驗證並清理 cite_key"""
        if (
            not hasattr(reference, "cite_key")
            or not reference.cite_key
            or not reference.cite_key.strip()
        ):
            msg = "參考文獻缺少有效的 cite_key"
            raise ValueError(msg)
        return reference.cite_key.strip()

    def __validate_and_clean_entry_type(self, reference: Reference) -> str:
        """驗證並清理 entry_type"""
        if (
            not hasattr(reference, "entry_type")
            or not reference.entry_type
            or not reference.entry_type.strip()
        ):
            msg = f"參考文獻 {reference.cite_key} 缺少有效的 entry_type"
            raise ValueError(msg)
        return reference.entry_type.strip().lower()

    def __is_empty_value(self, value: Any) -> bool:
        """檢查值是否為空"""
        return value is None or not str(value).strip()

    def __format_field_value(self, value: Any, field_name: str) -> str:
        """格式化欄位值"""
        str_value = str(value).strip()

        if field_name == "author":
            str_value = self.__fix_author_format(str_value)

        # 數字欄位不需要引號
        if field_name in ["year", "volume", "number"] and str_value.isdigit():
            return str_value

        # 其他欄位用大括號包圍並轉義特殊字符
        escaped_value = self.__escape_special_chars(str_value)
        return f"{{{escaped_value}}}"

    def __escape_special_chars(self, text: str) -> str:
        """轉義 BibTeX 特殊字符"""
        for char, escaped in self._escape_mappings.items():
            text = text.replace(char, escaped)
        return text

    def __create_error_entry(self, index: int, error_msg: str) -> str:
        """創建錯誤條目"""
        return f"""@misc{{error_ref_{index},
  title = {{Reference processing error}},
  note = {{Error: {error_msg}}},
}}

"""

    def __generate_temp_bibtex_path(self) -> str:
        """生成臨時 BibTeX 檔案路徑"""
        filename = f"references_{uuid.uuid4().hex[:8]}.bib"
        return str(self.temp_dir / filename)

    def __create_empty_bibtex_file(self) -> str:
        """創建空的 BibTeX 檔案"""
        output_path = self.__generate_temp_bibtex_path()
        content = [
            "% Empty BibTeX bibliography file",
            "% Generated automatically",
            "% No references available",
            "",
        ]

        with Path(output_path).open("w", encoding="utf-8") as f:
            f.write("\n".join(content))

        return output_path

    def __fix_author_format(self, author_string: str) -> str:
        """修復 BibTeX 作者格式為標準的 'and' 分隔格式"""
        if not author_string:
            return author_string

        # 如果已經是正確格式, 直接返回
        if " and " in author_string and "," not in author_string:
            return author_string

        # 統一處理: 先按逗號分割, 然后用 'and' 連接
        authors = [
            a.strip()
            for a in author_string.replace(" and ", ",").split(",")
            if a.strip()
        ]
        return " and ".join(authors)

"""
BibTeX 生成器服務 - 從資料庫參考文獻資料生成 BibTeX 檔案
"""

import os
import tempfile
import uuid
from pathlib import Path
from typing import Any

from models.thesis import Reference


class BibTeXGenerator:
    """BibTeX 檔案生成器 - 簡化版本"""

    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir())
        self._escape_mappings = {
            "&": "\\&",
            "%": "\\%",
            "$": "\\$",
            "#": "\\#",
            "_": "\\_",
        }

    def generate_bibtex_file(
        self,
        references: list[Reference],
        output_path: str | None = None,
        debug: bool = False,
    ) -> str:
        """生成 BibTeX 檔案"""
        if not references:
            return self._create_empty_bibtex_file()

        content = self._generate_bibtex_content(references, debug)
        output_path = output_path or self._generate_temp_bibtex_path()

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        if debug:
            print(f"BibTeX 檔案已生成: {output_path}")

        return output_path

    def _generate_bibtex_content(
        self, references: list[Reference], debug: bool = False,
    ) -> str:
        """生成 BibTeX 格式內容"""
        entries = []

        for i, ref in enumerate(references):
            try:
                entry = self._convert_reference_to_bibtex(ref)
                entries.append(entry)
                if debug:
                    print(
                        f"✓ 參考文獻 {i+1} 處理成功: {getattr(ref, 'cite_key', 'unknown')}",
                    )
            except Exception as e:
                if debug:
                    print(f"✗ 參考文獻 {i+1} 處理失敗: {e}")
                entries.append(self._create_error_entry(i + 1, str(e)))

        header = [
            "% BibTeX bibliography file",
            "% Generated automatically from database",
            "% Encoding: UTF-8",
            "",
        ]

        return "\n".join(header + entries)

    def _convert_reference_to_bibtex(self, reference: Reference) -> str:
        """將參考文獻轉換為 BibTeX 條目"""
        cite_key = self._validate_and_clean_cite_key(reference)
        entry_type = self._validate_and_clean_entry_type(reference)

        entry_lines = [f"@{entry_type}{{{cite_key},"]

        field_mappings = {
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

        # 添加非空欄位
        field_added = False
        for field_name, field_value in field_mappings.items():
            if not self._is_empty_value(field_value):
                formatted_value = self._format_field_value(field_value, field_name)
                entry_lines.append(f"  {field_name} = {formatted_value},")
                field_added = True

        # 確保至少有一個欄位
        if not field_added:
            entry_lines.append("  note = {Incomplete reference data},")

        # 移除最後一個逗號並結束
        entry_lines[-1] = entry_lines[-1].removesuffix(",")

        entry_lines.extend(["}", ""])
        return "\n".join(entry_lines)

    def _validate_and_clean_cite_key(self, reference: Reference) -> str:
        """驗證並清理 cite_key"""
        if (
            not hasattr(reference, "cite_key")
            or not reference.cite_key
            or not reference.cite_key.strip()
        ):
            msg = "參考文獻缺少有效的 cite_key"
            raise ValueError(msg)
        return reference.cite_key.strip()

    def _validate_and_clean_entry_type(self, reference: Reference) -> str:
        """驗證並清理 entry_type"""
        if (
            not hasattr(reference, "entry_type")
            or not reference.entry_type
            or not reference.entry_type.strip()
        ):
            msg = f"參考文獻 {reference.cite_key} 缺少有效的 entry_type"
            raise ValueError(msg)
        return reference.entry_type.strip().lower()

    def _is_empty_value(self, value: Any) -> bool:
        """檢查值是否為空"""
        return value is None or not str(value).strip()

    def _format_field_value(self, value: Any, field_name: str) -> str:
        """格式化欄位值"""
        str_value = str(value).strip()

        if field_name == "author":
            str_value = self._fix_author_format(str_value)

        # 數字欄位不需要引號
        if field_name in ["year", "volume", "number"] and str_value.isdigit():
            return str_value

        # 其他欄位用大括號包圍並轉義特殊字符
        escaped_value = self._escape_special_chars(str_value)
        return f"{{{escaped_value}}}"

    def _escape_special_chars(self, text: str) -> str:
        """轉義 BibTeX 特殊字符"""
        for char, escaped in self._escape_mappings.items():
            text = text.replace(char, escaped)
        return text

    def _create_error_entry(self, index: int, error_msg: str) -> str:
        """創建錯誤條目"""
        return f"""@misc{{error_ref_{index},
  title = {{Reference processing error}},
  note = {{Error: {error_msg}}},
}}

"""

    def _generate_temp_bibtex_path(self) -> str:
        """生成臨時 BibTeX 檔案路徑"""
        filename = f"references_{uuid.uuid4().hex[:8]}.bib"
        return str(self.temp_dir / filename)

    def _create_empty_bibtex_file(self) -> str:
        """創建空的 BibTeX 檔案"""
        output_path = self._generate_temp_bibtex_path()
        content = [
            "% Empty BibTeX bibliography file",
            "% Generated automatically",
            "% No references available",
            "",
        ]

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(content))

        return output_path

    def generate_bibtex_from_thesis(self, thesis, debug: bool = False) -> str:
        """從論文物件生成 BibTeX 檔案"""
        if not hasattr(thesis, "references") or not thesis.references:
            return self._create_empty_bibtex_file()
        return self.generate_bibtex_file(thesis.references, debug=debug)

    def cleanup_temp_files(self, file_paths: list[str]) -> None:
        """清理臨時檔案"""
        for file_path in file_paths:
            try:
                if os.path.exists(file_path) and file_path.startswith(
                    str(self.temp_dir),
                ):
                    os.remove(file_path)
            except Exception:
                pass  # 忽略清理錯誤

    def _fix_author_format(self, author_string: str) -> str:
        """修復 BibTeX 作者格式為標準的 "and" 分隔格式"""
        # 已經是正確格式
        if " and " in author_string and "," not in author_string:
            return author_string

        # 處理混合格式 "A, B, C, and D" -> "A and B and C and D"
        if "," in author_string and " and " in author_string:
            # 先按 " and " 分割，再處理每部分的逗號
            parts = author_string.split(" and ")
            all_authors = []

            for part in parts:
                # 移除前後的逗號和空格，然後按逗號分割
                clean_part = part.strip().strip(",")
                if "," in clean_part:
                    sub_authors = [
                        a.strip() for a in clean_part.split(",") if a.strip()
                    ]
                    all_authors.extend(sub_authors)
                else:
                    all_authors.append(clean_part)

            return " and ".join(all_authors)

        # 只有逗號分隔的格式 "A, B, C" -> "A and B and C"
        if "," in author_string:
            authors = [a.strip() for a in author_string.split(",") if a.strip()]
            return " and ".join(authors)

        return author_string


class DatabaseBibTeXService:
    """資料庫 BibTeX 服務 - 簡化版本"""

    def __init__(self):
        self.generator = BibTeXGenerator()
        self._temp_files = []

    def create_bibliography_for_thesis(self, thesis, debug: bool = False) -> str:
        """為論文創建參考文獻 BibTeX 檔案"""
        try:
            bibtex_path = self.generator.generate_bibtex_from_thesis(thesis, debug)
            self._temp_files.append(bibtex_path)
            return bibtex_path
        except Exception as e:
            msg = f"生成 BibTeX 檔案失敗: {e}"
            raise Exception(msg)

    def create_bibliography_from_references(
        self, references: list[Reference], debug: bool = False,
    ) -> str:
        """從參考文獻列表創建 BibTeX 檔案"""
        try:
            bibtex_path = self.generator.generate_bibtex_file(references, debug=debug)
            self._temp_files.append(bibtex_path)
            return bibtex_path
        except Exception as e:
            msg = f"從參考文獻列表生成 BibTeX 檔案失敗: {e}"
            raise Exception(msg)

    def cleanup(self):
        """清理所有臨時檔案"""
        self.generator.cleanup_temp_files(self._temp_files)
        self._temp_files.clear()

    def __del__(self):
        """析構時清理臨時檔案"""
        self.cleanup()


# BibTeX 條目類型和欄位說明
BIBTEX_ENTRY_TYPES = {
    "article": {
        "description": "期刊文章",
        "required_fields": ["author", "title", "journal", "year"],
        "optional_fields": ["volume", "number", "pages", "note", "url"],
    },
    "book": {
        "description": "書籍",
        "required_fields": ["author", "title", "publisher", "year"],
        "optional_fields": ["volume", "series", "address", "edition", "note", "url"],
    },
    "inproceedings": {
        "description": "會議論文",
        "required_fields": ["author", "title", "booktitle", "year"],
        "optional_fields": ["pages", "publisher", "address", "note", "url"],
    },
    "misc": {
        "description": "其他類型",
        "required_fields": [],
        "optional_fields": ["author", "title", "year", "note", "url"],
    },
}

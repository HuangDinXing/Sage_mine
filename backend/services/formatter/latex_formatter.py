import re

from services.base_service import BaseService


class LaTeXFormatter(BaseService):
    def __init__(self):
        super().__init__()

        # 匹配 block 數學公式 $$...$$（允許換行）- 放在前面以優先處理
        self.block_pattern = re.compile(r"\$\$(.*?)\$\$", re.DOTALL)

        # 匹配 inline 數學公式 $...$（非貪婪匹配，避免跨越多個公式）
        # 使用負前瞻確保不匹配 $$
        self.inline_pattern = re.compile(r"(?<!\$)\$([^$]+?)\$(?!\$)")

        # 匹配中文字符
        self.chinese_pattern = re.compile(r"[\u4e00-\u9fff]")

        # 匹配英文字母和數字
        self.alphanumeric_pattern = re.compile(r"[a-zA-Z0-9]")

    def format_latex(self, content: str) -> str:
        if not content:
            return content

        # 先處理 block 公式，再處理 inline 公式
        # 這樣可以避免 block 公式被誤認為 inline 公式
        content = self._format_formulas(content, self.block_pattern, "$$")
        content = self._format_formulas(content, self.inline_pattern, "$")

        return content

    def _format_formulas(
        self,
        content: str,
        pattern: re.Pattern,
        marker: str,
    ) -> str:
        def replace_formula(match):
            formula_content = match.group(1).strip()

            self.logger.debug(f"Found formula: '{formula_content}'")

            # 修復 LaTeX 公式中的轉義問題
            formula_content = formula_content.replace("\\_", "_").replace("|", "\\|")

            # 處理 \left{ 、\left} 、\right{ 、\right} 的情況，確保大括號前有反斜線
            formula_content = re.sub(r"\\(left|right)([{}])", r"\\\1\\\2", formula_content)

            # 獲取匹配位置前後的字元
            start_pos = match.start()
            end_pos = match.end()

            # 檢查前後是否需要添加空格（只有空格字元才不添加）
            prefix = " " if start_pos == 0 or content[start_pos - 1] != " " else ""
            suffix = " " if end_pos == len(content) or content[end_pos] != " " else ""

            result = f"{prefix}{marker}{formula_content}{marker}{suffix}"

            self.logger.debug(f"Replacing formula: '{formula_content}' with '{result}'")

            return result

        return pattern.sub(replace_formula, content)

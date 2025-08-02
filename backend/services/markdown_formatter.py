import re
from dataclasses import dataclass
from typing import List

import mistune
from mistune.renderers.markdown import MarkdownRenderer


@dataclass
class FigureInfo:
    """圖片資訊"""

    original_text: str
    caption: str
    path: str
    label: str
    number: int


@dataclass
class TableInfo:
    """表格資訊"""

    original_text: str
    caption: str
    label: str
    number: int


@dataclass
class EquationInfo:
    """公式資訊"""

    original_text: str
    label: str
    number: int


class ThesisMarkdownRenderer(MarkdownRenderer):
    """自定義的論文 Markdown 渲染器，添加自動編號功能"""

    def __init__(self, formatter):
        super().__init__()
        self.formatter = formatter

    def _debug_token(self, token, method_name=""):
        """調試方法：打印 token 結構"""
        if hasattr(self.formatter, "debug_mode") and self.formatter.debug_mode:
            print(f"[DEBUG] {method_name} - Token: {token}")
            if hasattr(token, "get"):
                print(f"[DEBUG] {method_name} - Attrs: {token.get('attrs', {})}")
                print(f"[DEBUG] {method_name} - Children: {token.get('children', [])}")

    def _preprocess_image_path(self, src: str) -> str:
        """
        前處理圖片路徑，將相對路徑轉換為絕對路徑

        :param src: 原始圖片路徑
        :return: 處理後的圖片路徑
        """
        # 如果是網路路徑（http/https）或已經是絕對路徑，直接返回
        if src.startswith(("http://", "https://", "/app/")):
            return src

        # 如果是以 /files 開頭的相對路徑，轉換為絕對路徑
        if src.startswith("/files/"):
            return f"/app{src}"

        # 其他情況直接返回原路徑
        return src

    def heading(self, token, state):
        """處理標題 - 一律依賴 Pandoc 自動編號"""
        level = token["attrs"]["level"]
        text = self.render_children(token, state)
        return "#" * level + " " + text + "\n\n"

    def image(self, token, state):
        """處理圖片，添加自動標號"""
        self.formatter.figure_counter += 1

        # 正確獲取圖片 URL 和 alt 文字
        attrs = token.get("attrs", {})
        src = attrs.get("src", attrs.get("url", ""))

        # 嘗試多種方式獲取 alt 文字
        alt = attrs.get("alt", "")
        if not alt:
            alt = attrs.get("title", "")
        if not alt:
            # 從 children 中獲取
            children_text = self.render_children(token, state)
            alt = children_text.strip() if children_text else ""
        if not alt:
            alt = f"圖片 {self.formatter.figure_counter}"

        # 前處理圖片路徑
        processed_src = self._preprocess_image_path(src)

        label = f"fig:{self.formatter.figure_counter:03d}"

        # 儲存圖片資訊
        figure_info = FigureInfo(
            original_text=f"![{alt}]({src})",
            caption=alt,
            path=processed_src,
            label=label,
            number=self.formatter.figure_counter,
        )
        self.formatter.figures.append(figure_info)

        # 使用 pandoc-crossref 標準格式，caption 放在 alt 文字中
        # Pandoc 會自動處理 caption 的格式和編號
        return f"![{alt}]({processed_src}){{#{label}}}\n\n"

    def table(self, token, state):
        """處理表格，添加自動標號"""
        self.formatter.table_counter += 1

        # 解析表格結構
        lines = []
        header_cells = []
        body_rows = []

        for child in token.get("children", []):
            if child.get("type") == "table_head":
                # 處理表格標題
                for cell in child.get("children", []):
                    if cell.get("type") == "table_cell":
                        cell_content = self.render_children(cell, state)
                        header_cells.append(cell_content.strip())

            elif child.get("type") == "table_body":
                # 處理表格主體
                for row in child.get("children", []):
                    if row.get("type") == "table_row":
                        row_cells = []
                        for cell in row.get("children", []):
                            if cell.get("type") == "table_cell":
                                cell_content = self.render_children(cell, state)
                                row_cells.append(cell_content.strip())
                        if row_cells:
                            body_rows.append(row_cells)

        # 構建 Markdown 表格
        if header_cells:
            lines.append("| " + " | ".join(header_cells) + " |")
            lines.append("| " + " | ".join(["---"] * len(header_cells)) + " |")

        for row in body_rows:
            lines.append("| " + " | ".join(row) + " |")

        table_content = "\n".join(lines)

        # 生成基於表格內容的描述
        if header_cells:
            # 使用表格的欄位名稱生成描述
            table_description = f"{' '.join(header_cells[:2])}{'等' if len(header_cells) > 2 else ''}數據表"
        else:
            table_description = "數據表"

        caption = f"表 {self.formatter.table_counter}: {table_description}"
        label = f"tbl:{self.formatter.table_counter:03d}"

        # 儲存表格資訊
        table_info = TableInfo(
            original_text="[TABLE]",
            caption=caption,
            label=label,
            number=self.formatter.table_counter,
        )
        self.formatter.tables.append(table_info)

        # 使用 pandoc-crossref 標準格式：Table: Caption {#label}
        # 這樣 Pandoc 會自動處理表格的 caption 格式和編號
        table_with_caption = (
            f"{table_content}\n\nTable: {table_description} {{#{label}}}\n\n"
        )

        return table_with_caption

    def paragraph(self, token, state):
        """處理段落"""
        text = self.render_children(token, state)

        processed_text = self._process_special_indentation(text)

        # Markdown 需要雙換行符來分隔段落
        return processed_text + "\n\n"

    def block_code(self, token, state):
        """處理程式碼區塊"""
        code = token["raw"]
        info = token.get("info", "")

        # 一般程式碼區塊，確保末尾有雙換行符
        if info:
            return f"```{info}\n{code}\n```\n\n"

        return f"```\n{code}\n```\n\n"

    def codespan(self, token, state):
        """處理行內程式碼，檢查是否為行內數學公式"""
        text = token["raw"]

        # 一般行內程式碼
        return f"`{text}`"

    # 支援表格相關的插件方法
    def table_head(self, token, state):
        """渲染表格頭部"""
        return self.render_children(token, state)

    def table_body(self, token, state):
        """渲染表格主體"""
        return self.render_children(token, state)

    def table_row(self, token, state):
        """渲染表格行"""
        cells = self.render_children(token, state)
        return f"| {cells} |\n"

    def table_cell(self, token, state):
        """渲染表格單元格"""
        content = self.render_children(token, state)
        # 檢查是否是最後一個單元格
        if hasattr(state, "_table_cell_index"):
            state._table_cell_index += 1
            if state._table_cell_index < len(
                token.get("parent", {}).get("children", [])
            ):
                return f"{content} |"
        return content

    # 支援其他插件方法
    def strikethrough(self, token, state):
        return "~~" + self.render_children(token, state) + "~~"

    def footnote_ref(self, token, state):
        key = token["attrs"]["key"]
        return f"[^{key}]"

    def footnotes(self, token, state):
        return self.render_children(token, state)

    def footnote_item(self, token, state):
        key = token["attrs"]["key"]
        content = self.render_children(token, state)
        return f"[^{key}]: {content}\n"

    def task_list_item(self, token, state):
        checked = token["attrs"].get("checked", False)
        checkbox = "[x]" if checked else "[ ]"
        content = self.render_children(token, state)
        return f"- {checkbox} {content}\n"

    def _process_special_indentation(self, text: str) -> str:
        """
        處理特殊縮排（超過一般段落縮排的額外縮排）

        普通段落：由LaTeX模板自動縮排，不需要特別處理
        特殊縮排：用戶明確指定的額外縮排，如引用、子段落等

        支援的特殊縮排方式：
        1. 多個全形空格（超過2個）
        2. 多個普通空格（超過4個）
        3. 特殊語法指定的縮排

        :param text: 段落文字
        :return: 處理後的文字
        """
        if not text.strip():
            return text

        # 檢測開頭的空格縮排
        leading_spaces = len(text) - len(text.lstrip(" "))
        # 檢測開頭的全形空格縮排
        leading_fullwidth_spaces = len(text) - len(text.lstrip("　"))

        # 移除原始縮排
        clean_text = text.lstrip(" 　")

        # 只處理明顯的額外縮排（超過正常段落縮排的部分）
        if leading_fullwidth_spaces >= 2:  # 2個以上全形空格視為特殊縮排
            # 每2個全形空格作為一個額外縮排單位
            extra_indent_level = leading_fullwidth_spaces // 2
            indent_command = "\\hspace{" + f"{extra_indent_level * 2}em" + "}"
            return f"{indent_command}{clean_text}"
        elif leading_spaces >= 8:  # 8個以上普通空格視為特殊縮排（超過正常的4個空格）
            # 每4個空格作為一個額外縮排單位，但扣除第一個正常縮排
            extra_indent_level = (leading_spaces - 4) // 4
            if extra_indent_level > 0:
                indent_command = "\\hspace{" + f"{extra_indent_level * 2}em" + "}"
                return f"{indent_command}{clean_text}"

        # 普通段落或輕微縮排，交給LaTeX模板處理
        return text


class MarkdownFormatter:
    """
    Markdown 格式化器，專為學術論文設計，完全依賴 Pandoc 自動編號：

    📄 內容處理功能：
    - 標題編號：完全依賴 Pandoc --number-sections 自動編號
    - 支援標準 Markdown 語法：標題、段落、粗體、斜體、列表、程式碼區塊等

    🖼️ 媒體與圖表處理：
    - 圖片自動標號：將 ![caption](path) 轉換為 ![caption](path){#fig:xxx} + ": 圖 N: caption"
    - 表格自動標號：為 Markdown 表格添加編號和標籤 "Table: 表 N {#tbl:xxx}"
    - 自動生成圖目錄和表目錄（標題不編號）

    🧮 數學公式處理：
    - 公式自動編號：為 $$...$$ 數學公式添加編號標籤 {#eq:xxx}
    - 支援行內數學公式 $...$

    🔗 交叉引用處理：
    - 將 @fig:xxx, @tbl:xxx, @eq:xxx 轉換為 [@fig:xxx] 等引用格式

    📊 摘要統計：
    - 追蹤並統計圖片、表格、公式數量
    - 提供格式化摘要資訊

    使用方式：
    ```python
    formatter = MarkdownFormatter()
    formatted_content = formatter.format_thesis_content(markdown_text)
    ```
    """

    def __init__(self, debug_mode=False):
        self.figure_counter = 0
        self.table_counter = 0
        self.equation_counter = 0  # 註解掉公式計數器
        self.figures: List[FigureInfo] = []
        self.tables: List[TableInfo] = []
        self.equations: List[EquationInfo] = []  # 註解掉公式列表
        self.debug_mode = debug_mode

        # 初始化自定義渲染器
        self.renderer = ThesisMarkdownRenderer(self)

        # 初始化 mistune 解析器，使用自定義渲染器
        self.markdown = mistune.create_markdown(
            renderer=self.renderer,
            plugins=["strikethrough", "footnotes", "table", "task_lists"],
        )

    def _reset_counters(self):
        """重置所有計數器"""
        self.figure_counter = 0
        self.table_counter = 0
        self.equation_counter = 0
        self.figures.clear()
        self.tables.clear()
        self.equations.clear()

    def _post_process(self, content: str) -> str:
        """後處理：處理交叉引用和其他格式化"""
        content = self._process_table_captions(content)
        content = self._process_cross_references(content)
        return content

    def _process_table_captions(self, content: str) -> str:
        """
        處理 Table: 語法
        將用戶定義的 "Table: 說明文字" 行，並將說明文字整合到下一個表格的 caption 中
        """
        lines = content.split("\n")
        result_lines = []
        pending_user_caption = None

        i = 0
        while i < len(lines):
            line = lines[i]

            # 檢查是否為用戶手寫的 Table: 語法（不包含標籤）
            if re.match(r"^Table:\s*(.+)$", line.strip()) and not re.search(
                r"\{#[^}]+\}", line
            ):
                # 暫存用戶的 caption，等待下一個自動生成的 caption
                pending_user_caption = (
                    re.match(r"^Table:\s*(.+)$", line.strip()).group(1).strip()
                )
                # 不將此行加入結果
                i += 1
                continue

            # 檢查是否為自動生成的表格 caption（包含標籤）
            elif re.match(r"^Table:\s*(.+)\s*\{#[^}]+\}$", line.strip()):
                if pending_user_caption:
                    # 有用戶提供的說明文字，替換自動生成的描述
                    label_match = re.search(r"\{#[^}]+\}", line)
                    label = label_match.group(0) if label_match else ""
                    new_caption = f"Table: {pending_user_caption} {label}"
                    result_lines.append(new_caption)
                    pending_user_caption = None  # 重置
                else:
                    # 沒有用戶提供的說明，保留自動生成的
                    result_lines.append(line)
                i += 1
                continue

            # 其他行直接添加
            result_lines.append(line)
            i += 1

        return "\n".join(result_lines)

    def _process_cross_references(self, content: str) -> str:
        """
        處理交叉引用
        將 @fig:xxx, @tbl:xxx, @eq:xxx 轉換為 pandoc-crossref 標準格式
        確保只轉換標籤部分，不包含後續文字
        """
        # 使用更精確的正則表達式，只匹配英文字母、數字和連字符的標籤
        # [a-zA-Z0-9\-]+ 確保只匹配英文字母數字，不包含中文
        content = re.sub(r"@fig:([a-zA-Z0-9\-]+)", r"[@fig:\1]", content)
        content = re.sub(r"@tbl:([a-zA-Z0-9\-]+)", r"[@tbl:\1]", content)
        # content = re.sub(r"@eq:([a-zA-Z0-9\-]+)", r"[@eq:\1]", content)  # 註解掉公式交叉引用
        return content

    def generate_toc(self, content: str) -> str:
        """生成目錄"""
        lines = content.split("\n")
        toc_lines = ["# 目錄 {-}\n"]  # 使用 {-} 防止被自動編號

        for line in lines:
            heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
            if heading_match:
                level = len(heading_match.group(1))
                title = heading_match.group(2).strip()

                # 移除可能的標籤
                title = re.sub(r"\{#[^}]+\}", "", title).strip()
                # 移除可能的 {-} 標記，避免重複
                title = re.sub(r"\s*\{-\}\s*$", "", title).strip()

                # 生成目錄項目
                indent = "  " * (level - 1)
                toc_lines.append(f"{indent}- {title}")

        return "\n".join(toc_lines)

    def generate_list_of_figures(self) -> str:
        """生成圖目錄"""
        if not self.figures:
            return ""

        lines = ["# 圖目錄 {-}\n"]  # 使用 {-} 防止被自動編號
        for figure in self.figures:
            lines.append(f"圖 {figure.number}: {figure.caption}")

        return "\n".join(lines)

    def generate_list_of_tables(self) -> str:
        """生成表目錄"""
        if not self.tables:
            return ""

        lines = ["# 表目錄 {-}\n"]  # 使用 {-} 防止被自動編號
        for table in self.tables:
            lines.append(f"表 {table.number}: {table.caption}")

        return "\n".join(lines)

    def add_metadata(
        self,
        content: str,
        title: str = "",
        author: str = "",
        date: str = "",
        keywords: List[str] = None,
    ) -> str:
        """添加 YAML front matter 元數據"""
        metadata_lines = ["---"]

        if title:
            metadata_lines.append(f'title: "{title}"')
        if author:
            metadata_lines.append(f'author: "{author}"')
        if date:
            metadata_lines.append(f'date: "{date}"')
        if keywords:
            metadata_lines.append(f'keywords: {", ".join(keywords)}')

        metadata_lines.extend(
            [
                "documentclass: article",
                "geometry: margin=2.5cm",
                "fontsize: 12pt",
                "linestretch: 1.5",
                "---",
                "",
            ]
        )

        return "\n".join(metadata_lines) + content

    def format_thesis_content(self, content: str) -> str:
        """
        完整格式化論文內容

        :param content: 原始 Markdown 內容
        :return: 格式化後的 Markdown 內容
        """
        if not content:
            return ""

        # 重置計數器
        self._reset_counters()

        # 預處理：保護數學公式不被 mistune 解析器修改
        protected_content, math_placeholders = self._protect_math_formulas(content)

        # 預處理：處理特殊的縮排語法
        preprocessed_content = self._preprocess_indentation_syntax(protected_content)

        # 使用自定義渲染器處理內容
        formatted_content = self.markdown(preprocessed_content)

        # 還原數學公式並添加編號
        formatted_content = self._restore_math_formulas(
            formatted_content, math_placeholders
        )

        # 後處理：處理交叉引用
        formatted_content = self._post_process(formatted_content)

        return formatted_content

    def _preprocess_indentation_syntax(self, content: str) -> str:
        """
        預處理特殊縮排語法

        支援語法：
        1. {indent:2} 在段落開始處添加2個字符的縮排
        2. {indent} 預設縮排（2個字符）
        3. 保持原有的空格和全形空格縮排

        :param content: 原始Markdown內容
        :return: 處理後的內容
        """
        lines = content.split("\n")
        processed_lines = []

        for line in lines:
            # 檢查是否包含縮排標記 {indent} 或 {indent:數字}
            if "{indent" in line:
                # 替換 {indent:數字} 語法
                line = re.sub(
                    r"\{indent:(\d+)\}",
                    lambda m: "　" * int(m.group(1)),
                    line,
                )
                # 替換 {indent} 語法（預設2個全形空格）
                line = re.sub(r"\{indent\}", "　　", line)

            processed_lines.append(line)

        return "\n".join(processed_lines)

    def _protect_math_formulas(self, content: str) -> tuple[str, dict]:
        """
        保護數學公式不被 mistune 解析器修改
        將數學公式替換為佔位符，並返回佔位符映射表

        :param content: 原始內容
        :return: (保護後的內容, 數學公式映射表)
        """
        import uuid

        protected_content = content
        math_placeholders = {}

        # 1. 先匹配塊級數學公式 $$...$$
        block_math_pattern = r"\$\$[\s\S]*?\$\$"
        block_matches = re.finditer(block_math_pattern, content)

        for match in block_matches:
            original_formula = match.group(0)
            placeholder_id = f"MATH_BLOCK_{uuid.uuid4().hex[:8]}"
            placeholder = f"<!-- {placeholder_id} -->"

            math_placeholders[placeholder_id] = original_formula
            protected_content = protected_content.replace(
                original_formula, placeholder, 1
            )

        # 2. 再匹配行內數學公式 $...$
        # 使用負向前瞻和負向後顧確保不是 $$...$$
        inline_math_pattern = r"(?<!\$)\$(?!\$)([^$\n]+?)\$(?!\$)"
        inline_matches = re.finditer(inline_math_pattern, protected_content)

        for match in inline_matches:
            original_formula = match.group(0)
            placeholder_id = f"MATH_INLINE_{uuid.uuid4().hex[:8]}"
            placeholder = f"<!-- {placeholder_id} -->"

            math_placeholders[placeholder_id] = original_formula
            protected_content = protected_content.replace(
                original_formula, placeholder, 1
            )

        return protected_content, math_placeholders

    def _restore_math_formulas(self, content: str, math_placeholders: dict) -> str:
        """
        還原數學公式並添加編號

        :param content: 處理後的內容
        :param math_placeholders: 數學公式映射表
        :return: 還原並編號後的內容
        """
        restored_content = content

        for placeholder_id, original_formula in math_placeholders.items():
            placeholder = f"<!-- {placeholder_id} -->"

            # 區分塊級和行內數學公式
            if placeholder_id.startswith("MATH_BLOCK_"):
                # 塊級數學公式：添加編號
                self.equation_counter += 1
                label = f"eq:{self.equation_counter:03d}"

                # 提取公式內容（去除外層 $$）
                equation_content = original_formula[2:-2].strip()

                # 儲存公式資訊
                equation_info = EquationInfo(
                    original_text=original_formula,
                    label=label,
                    number=self.equation_counter,
                )
                self.equations.append(equation_info)

                # TODO: 待討論是否保留這個功能
                # 生成帶編號的公式
                # numbered_formula = f"$$\n{equation_content} \\tag{{{self.equation_counter}}}\n$$ {{#{label}}}\n\n"
                numbered_formula = original_formula

                # 替換佔位符
                restored_content = restored_content.replace(
                    placeholder, numbered_formula
                )

            elif placeholder_id.startswith("MATH_INLINE_"):
                # 行內數學公式：直接還原，不添加編號
                restored_content = restored_content.replace(
                    placeholder, original_formula
                )

        return restored_content

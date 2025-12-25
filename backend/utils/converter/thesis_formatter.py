#!/usr/bin/env python3

import re


class ThesisFormatter:
    """
    圖片自動標號: 將 ![caption](path) 轉換為 ![caption](path)[{#fig:xxx}]

    暫時沒有以下功能:
    - 表格自動標號: 為 Markdown 表格添加編號和標籤 "Table: 表 N {#tbl:xxx}"
    - 數學公式處理: 為 $...$ 跟 $$...$$ 數學公式添加編號標籤 {#eq:xxx}
    """

    def __init__(self) -> None:
        self.figure_counter = 0

    def format_content(self, content: str) -> str:
        self.figure_counter = 0

        # Regex to match image markdown: ![alt](src) or ![alt](src "title")
        image_pattern = r'!\[([^\]]*)\]\(([^"\s]+)(?:\s*"([^"]*)")?\)'

        def replace_image(match: re.Match[str]) -> str:
            self.figure_counter += 1
            alt = match.group(1).strip() or "未知圖片"
            src = match.group(2).strip()

            if src.startswith("/files/"):
                src = f"/app{src}"

            if src.startswith("files/"):
                src = f"/app/{src}"

            label = f"{{#fig:{self.figure_counter:03d}}}"

            return f"![{alt}]({src}){label}\n\n"

        return re.sub(image_pattern, replace_image, content)

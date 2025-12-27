import re

from services.base_service import BaseService


class MarkdownFormatter(BaseService):
    def __init__(self):
        super().__init__()

        # 粗體格式化的正規表達式
        self.bold_pattern = re.compile(r"(?<!\*)\*\*([^*]+?)\*\*(?!\*)")

    def format_markdown(self, content: str) -> str:
        if not content:
            return content

        # 先處理粗體文本
        return self._format_bold_text(content)


    def _format_bold_text(self, content: str) -> str:
        if not content:
            return content

        def replace_bold(match):
            bold_content = match.group(1).strip()

            self.logger.debug("Found bold text: '%s'", bold_content)

            # 獲取匹配位置前後的字元
            start_pos = match.start()
            end_pos = match.end()

            # 檢查前後是否需要添加空格(只有空格字元才不添加)
            prefix = " " if start_pos == 0 or content[start_pos - 1] != " " else ""
            suffix = " " if end_pos == len(content) or content[end_pos] != " " else ""

            result = f"{prefix}**{bold_content}**{suffix}"

            self.logger.debug("Replacing bold text: '%s' with '%s'", bold_content, result)

            return result

        return self.bold_pattern.sub(replace_bold, content)

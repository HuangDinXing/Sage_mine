import mistune

from models.thesis.thesis import Thesis
from models.toc import TocItem


class TocExtractor:
    def extract_toc(self, thesis: Thesis) -> list[TocItem]:
        markdown = mistune.create_markdown(renderer=None)
        tokens, _state = markdown.parse(thesis.content)
        return list(self._iter_headings(tokens, thesis.content))

    def _iter_headings(
        self,
        tokens: list[dict],
        content: str,
    ):
        """Recursively iterate through tokens and yield heading items."""
        for token in tokens:
            heading = self._extract_heading_info(token, content)
            if heading:
                yield heading

            children = token.get("children")
            if children:
                yield from self._iter_headings(children, content)

    def _extract_heading_info(
        self,
        token: dict,
        content: str,
    ) -> TocItem | None:
        if token.get("type") != "heading":
            return None

        level = token.get("attrs", {}).get("level", 1)
        text = self._extract_text_from_children(token.get("children", []))

        # Construct heading markdown to find in content
        heading_marker = "#" * level
        heading_line = f"{heading_marker} {text.strip()}"

        pos = content.find(heading_line)
        if pos == -1:
            return None

        line_number = content.count("\n", 0, pos) + 1
        return TocItem(
            level=level,
            text=text.strip(),
            line_number=line_number,
        )

    def _extract_text_from_children(self, children: list) -> str:
        text_parts = []
        for child in children:
            if child.get("type") == "text":
                text_parts.append(child.get("raw", ""))
            elif child.get("children"):
                text_parts.append(
                    self._extract_text_from_children(child["children"]),
                )
        return "".join(text_parts)

class ParagraphChecker:
    def check_paragraph(
        self,
        paragraph: str,
        thesis_content: str,
    ) -> bool:
        if not paragraph or not thesis_content:
            return False

        return paragraph in thesis_content

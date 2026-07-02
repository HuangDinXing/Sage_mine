"""Tests for escape_image_alt: captions with brackets must not break links."""

from utils.markdown_parser.base import escape_image_alt


class TestEscapeImageAlt:
    def test_plain_caption_unchanged(self) -> None:
        assert escape_image_alt("圖1 系統架構") == "圖1 系統架構"

    def test_brackets_are_escaped(self) -> None:
        assert escape_image_alt("圖3 [來源: IEEE]") == "圖3 \\[來源: IEEE\\]"

    def test_backslash_is_escaped_first(self) -> None:
        assert escape_image_alt("a\\b") == "a\\\\b"

    def test_escaped_caption_round_trips_through_mistune(self) -> None:
        import mistune

        markdown = mistune.create_markdown(renderer=None)
        text = f"![{escape_image_alt('圖3 [來源: IEEE]')}](i.png)"
        tokens = markdown(text)
        assert isinstance(tokens, list)
        image = tokens[0]["children"][0]
        assert image["type"] == "image"
        assert image["attrs"]["url"] == "i.png"

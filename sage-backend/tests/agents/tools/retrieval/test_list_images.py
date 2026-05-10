from agents.tools.retrieval.list_images import (
    _IMAGE_LINE_TEMPLATE,
    _NO_IMAGES_MSG,
    Image,
    _extract_images,
    _list_images_impl,
)

# =============================================================================
# Tests
# =============================================================================


class TestExtractImages:
    def test_empty_content_returns_empty(self) -> None:
        assert _extract_images("") == []

    def test_no_images_returns_empty(self) -> None:
        content = "# Heading\n\nplain paragraph text\n"

        assert _extract_images(content) == []

    def test_single_image_against_dataclass(self) -> None:
        content = (
            "intro\n"                                  # 1
            "\n"                                       # 2
            "Look at ![alpha](a.png) for context.\n"   # 3
        )

        result = _extract_images(content)

        assert result == [
            Image(line_number=3, raw="![alpha](a.png)"),
        ]

    def test_multiple_images_on_same_line(self) -> None:
        content = (
            "intro\n"                                # 1
            "\n"                                     # 2
            "![a](a.png) and ![b](b.png) inline\n"   # 3
        )

        result = _extract_images(content)

        assert result == [
            Image(line_number=3, raw="![a](a.png)"),
            Image(line_number=3, raw="![b](b.png)"),
        ]

    def test_image_in_multi_line_paragraph_returns_precise_line(self) -> None:
        content = (
            "First line of paragraph\n"             # 1
            "second line\n"                         # 2
            "third line with ![x](x.png) here\n"    # 3
            "fourth line\n"                         # 4
        )

        result = _extract_images(content)

        assert result == [
            Image(line_number=3, raw="![x](x.png)"),
        ]

    def test_fenced_code_block_images_are_ignored(self) -> None:
        content = (
            "# Top\n"                # 1
            "\n"                     # 2
            "```\n"                  # 3
            "![fake](nope.png)\n"    # 4
            "```\n"                  # 5
            "\n"                     # 6
            "![real](real.png)\n"    # 7
        )

        result = _extract_images(content)

        assert result == [
            Image(line_number=7, raw="![real](real.png)"),
        ]

    def test_indented_code_block_images_are_ignored(self) -> None:
        content = (
            "intro\n"                    # 1
            "\n"                         # 2
            "    ![fake](nope.png)\n"    # 3 (indented = code block)
            "\n"                         # 4
            "![real](real.png)\n"        # 5
        )

        result = _extract_images(content)

        assert result == [
            Image(line_number=5, raw="![real](real.png)"),
        ]

    def test_html_block_images_are_ignored(self) -> None:
        content = (
            "intro\n"                  # 1
            "\n"                       # 2
            "<div>\n"                  # 3
            "![fake](nope.png)\n"      # 4
            "</div>\n"                 # 5
            "\n"                       # 6
            "![real](real.png)\n"      # 7
        )

        result = _extract_images(content)

        assert result == [
            Image(line_number=7, raw="![real](real.png)"),
        ]


class TestListImagesImpl:
    def test_no_images_returns_message(self) -> None:
        assert _list_images_impl("plain text\nmore text\n") == _NO_IMAGES_MSG

    def test_output_uses_template_with_line_and_raw(self) -> None:
        content = (
            "intro\n"                # 1
            "\n"                     # 2
            "![a](a.png)\n"          # 3
            "\n"                     # 4
            "text ![b](b.png) end\n" # 5
        )

        result = _list_images_impl(content)

        expected = "\n".join(
            [
                _IMAGE_LINE_TEMPLATE.format(line=3, raw="![a](a.png)"),
                _IMAGE_LINE_TEMPLATE.format(line=5, raw="![b](b.png)"),
            ],
        )
        assert result == expected

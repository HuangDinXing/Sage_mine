from agents.tools.retrieval.list_headings import (
    _HEADING_LINE_TEMPLATE,
    _NO_HEADINGS_MSG,
    Heading,
    _extract_headings,
    _list_headings_impl,
)

# =============================================================================
# Tests
# =============================================================================


class TestExtractHeadings:
    def test_empty_content_returns_empty(self) -> None:
        assert _extract_headings("") == []

    def test_levels_text_and_line_numbers_against_dataclass_list(self) -> None:
        content = (
            "# Chapter\n"
            "\n"
            "intro paragraph\n"
            "\n"
            "## Section\n"
            "\n"
            "### Subsection\n"
            "#### Detail\n"
            "##### Sub-detail\n"
            "###### Leaf\n"
        )

        result = _extract_headings(content)

        assert result == [
            Heading(level=1, text="Chapter", line_number=1, end_line=10),
            Heading(level=2, text="Section", line_number=5, end_line=10),
            Heading(level=3, text="Subsection", line_number=7, end_line=10),
            Heading(level=4, text="Detail", line_number=8, end_line=10),
            Heading(level=5, text="Sub-detail", line_number=9, end_line=10),
            Heading(level=6, text="Leaf", line_number=10, end_line=10),
        ]

    def test_inline_markdown_in_heading_text_preserved_verbatim(self) -> None:
        content = (
            "## **Bold Title**\n"
            "## *italic title*\n"
            "## `code title`\n"
            "## [link](https://example.com)\n"
        )

        result = _extract_headings(content)

        assert [item.text for item in result] == [
            "**Bold Title**",
            "*italic title*",
            "`code title`",
            "[link](https://example.com)",
        ]

    def test_text_after_marker_preserved_verbatim(self) -> None:
        content = "## Title ##\n### Trailing space   \n#### Plain\n"

        result = _extract_headings(content)

        assert [item.text for item in result] == [
            "Title ##",
            "Trailing space   ",
            "Plain",
        ]

    def test_duplicate_heading_text_yields_distinct_line_numbers(self) -> None:
        content = "# Intro\n\nbody\n\n# Intro\n"

        result = _extract_headings(content)

        assert [(h.text, h.line_number) for h in result] == [
            ("Intro", 1),
            ("Intro", 5),
        ]

    def test_fenced_code_block_heading_like_lines_are_ignored(self) -> None:
        content = (
            "# Real One\n"
            "\n"
            "```\n"
            "# fake heading\n"
            "## also fake\n"
            "```\n"
            "\n"
            "# Real Two\n"
        )

        result = _extract_headings(content)

        assert [(h.text, h.line_number) for h in result] == [
            ("Real One", 1),
            ("Real Two", 8),
        ]

    def test_indented_atx_recognized(self) -> None:
        content = (
            "intro\n"               # 1
            "\n"                    # 2
            "   ## Indented two\n"  # 3 (1-3 leading spaces still ATX per CommonMark)
        )

        result = _extract_headings(content)

        assert result == [
            Heading(level=2, text="Indented two", line_number=3, end_line=3),
        ]

    def test_setext_headings_are_ignored(self) -> None:
        content = (
            "Setext Title\n"   # 1
            "============\n"   # 2
            "\n"               # 3
            "# ATX Title\n"    # 4
        )

        result = _extract_headings(content)

        assert result == [
            Heading(level=1, text="ATX Title", line_number=4, end_line=4),
        ]

    def test_end_line_spans_to_next_same_or_higher_heading(self) -> None:
        content = (
            "# A\n"            # 1
            "body\n"            # 2
            "## A.1\n"           # 3
            "more\n"             # 4
            "## A.2\n"           # 5
            "## A.3\n"           # 6
            "# B\n"              # 7
            "tail\n"             # 8
        )

        result = _extract_headings(content)

        assert result == [
            Heading(level=1, text="A", line_number=1, end_line=6),
            Heading(level=2, text="A.1", line_number=3, end_line=4),
            Heading(level=2, text="A.2", line_number=5, end_line=5),
            Heading(level=2, text="A.3", line_number=6, end_line=6),
            Heading(level=1, text="B", line_number=7, end_line=8),
        ]


class TestListHeadingsImpl:
    def test_no_headings_returns_message(self) -> None:
        assert _list_headings_impl("plain text\n\nmore text\n") == _NO_HEADINGS_MSG

    def test_output_uses_template_with_single_and_multiline_spans(self) -> None:
        content = (
            "# Alpha\n"          # 1
            "intro\n"             # 2
            "## Beta\n"           # 3
            "## Gamma\n"          # 4
        )

        result = _list_headings_impl(content)

        expected = "\n".join(
            [
                _HEADING_LINE_TEMPLATE.format(span="1-4", marker="#", text="Alpha"),
                _HEADING_LINE_TEMPLATE.format(span="3", marker="##", text="Beta"),
                _HEADING_LINE_TEMPLATE.format(span="4", marker="##", text="Gamma"),
            ],
        )
        assert result == expected

from agents.tools.retrieval.list_tables import (
    _NO_TABLES_MSG,
    _TABLE_LINE_TEMPLATE,
    Table,
    _extract_tables,
    _list_tables_impl,
)

# =============================================================================
# Tests
# =============================================================================


class TestExtractTables:
    def test_empty_content_returns_empty(self) -> None:
        assert _extract_tables("") == []

    def test_no_tables_returns_empty(self) -> None:
        content = "# Heading\n\nparagraph text\n"

        assert _extract_tables(content) == []

    def test_single_table_against_dataclass_with_header_verbatim(self) -> None:
        content = (
            "intro\n"           # 1
            "\n"                # 2
            "| H1 | H2 |\n"     # 3
            "|----|----|\n"     # 4
            "| a  | b  |\n"     # 5
            "| c  | d  |\n"     # 6
        )

        result = _extract_tables(content)

        assert result == [
            Table(line_number=3, end_line=6, header_text="| H1 | H2 |"),
        ]

    def test_multiple_tables_have_independent_spans(self) -> None:
        content = (
            "| A | B |\n"      # 1
            "|---|---|\n"      # 2
            "| 1 | 2 |\n"      # 3
            "\n"               # 4
            "\n"               # 5
            "| C | D |\n"      # 6
            "|---|---|\n"      # 7
            "| 3 | 4 |\n"      # 8
            "| 5 | 6 |\n"      # 9
        )

        result = _extract_tables(content)

        assert result == [
            Table(line_number=1, end_line=3, header_text="| A | B |"),
            Table(line_number=6, end_line=9, header_text="| C | D |"),
        ]

    def test_fenced_code_block_table_like_lines_are_ignored(self) -> None:
        content = (
            "# Heading\n"            # 1
            "\n"                     # 2
            "```\n"                  # 3
            "| Fake | Header |\n"    # 4
            "|------|--------|\n"    # 5
            "| x    | y      |\n"    # 6
            "```\n"                  # 7
            "\n"                     # 8
            "plain text\n"           # 9
            "\n"                     # 10
            "| Real | Cols |\n"      # 11
            "|------|------|\n"      # 12
            "| a    | b    |\n"      # 13
        )

        result = _extract_tables(content)

        assert result == [
            Table(line_number=11, end_line=13, header_text="| Real | Cols |"),
        ]

    def test_nptable_no_pipe_form_recognized(self) -> None:
        content = (
            "before\n"     # 1
            "\n"           # 2
            "H1 | H2\n"    # 3
            "-- | --\n"    # 4
            "a  | b\n"     # 5
        )

        result = _extract_tables(content)

        assert result == [
            Table(line_number=3, end_line=5, header_text="H1 | H2"),
        ]


class TestListTablesImpl:
    def test_no_tables_returns_message(self) -> None:
        assert _list_tables_impl("plain text\nmore text\n") == _NO_TABLES_MSG

    def test_output_uses_template_with_raw_header(self) -> None:
        content = (
            "| A | B |\n"     # 1
            "|---|---|\n"     # 2
            "| 1 | 2 |\n"     # 3
            "\n"              # 4
            "| C | D |\n"     # 5
            "|---|---|\n"     # 6
            "| 3 | 4 |\n"     # 7
            "| 5 | 6 |\n"     # 8
        )

        result = _list_tables_impl(content)

        expected = "\n".join(
            [
                _TABLE_LINE_TEMPLATE.format(span="1-3", header="| A | B |"),
                _TABLE_LINE_TEMPLATE.format(span="5-8", header="| C | D |"),
            ],
        )
        assert result == expected

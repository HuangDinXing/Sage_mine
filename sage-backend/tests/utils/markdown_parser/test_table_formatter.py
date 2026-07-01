"""Tests for compact_tables: width-padded pipe tables -> compact ones."""

from utils.markdown_parser.steps.tables import compact_tables


class TestCompactTables:
    def test_padded_cells_are_trimmed(self) -> None:
        text = "| 項目                | 說明          |"
        assert compact_tables(text) == "| 項目 | 說明 |"

    def test_stretched_delimiter_becomes_fixed_dashes(self) -> None:
        text = "|---------------------|-------------------------|"
        assert compact_tables(text) == "| --- | --- |"

    def test_full_table_round_trips_compact(self) -> None:
        text = (
            "| 項目   | 數值   |\n"
            "|------|--------|\n"
            "| A    | 100    |"
        )
        assert compact_tables(text) == "| 項目 | 數值 |\n| --- | --- |\n| A | 100 |"

    def test_br_inside_cell_is_preserved(self) -> None:
        text = "| 標題<br>Sub | 12.34% |"
        assert compact_tables(text) == "| 標題<br>Sub | 12.34% |"

    def test_escaped_pipe_entity_is_preserved(self) -> None:
        text = "| a &#124; b | c |"
        assert compact_tables(text) == "| a &#124; b | c |"

    def test_non_table_text_is_unchanged(self) -> None:
        text = "just a paragraph\nwith | a stray pipe but not a table"
        assert compact_tables(text) == text

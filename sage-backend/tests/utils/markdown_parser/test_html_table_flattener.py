"""Tests for flatten_html_tables: MinerU HTML tables -> GFM pipe tables."""

from utils.markdown_parser.steps.html_tables import flatten_html_tables
from utils.markdown_parser.steps.tables import compact_tables


class TestFlattenHtmlTables:
    def test_simple_table_becomes_pipe(self) -> None:
        text = (
            "<table><tr><td>Method</td><td>Description</td></tr>"
            "<tr><td>Proposed</td><td>Autopilot</td></tr></table>"
        )
        assert flatten_html_tables(text) == (
            "| Method | Description |\n"
            "| --- | --- |\n"
            "| Proposed | Autopilot |"
        )

    def test_rowspan_value_fills_down(self) -> None:
        text = (
            "<table><tr><td>Concurrency</td><td>Method</td></tr>"
            '<tr><td rowspan="2">64</td><td>Related</td></tr>'
            "<tr><td>Proposed</td></tr></table>"
        )
        assert flatten_html_tables(text) == (
            "| Concurrency | Method |\n"
            "| --- | --- |\n"
            "| 64 | Related |\n"
            "| 64 | Proposed |"
        )

    def test_colspan_value_lands_in_first_column(self) -> None:
        text = (
            "<table><tr><td>A</td><td>B</td><td>C</td></tr>"
            '<tr><td colspan="3">4 vCPU</td></tr>'
            "<tr><td>1</td><td>2</td><td>3</td></tr></table>"
        )
        assert flatten_html_tables(text) == (
            "| A | B | C |\n"
            "| --- | --- | --- |\n"
            "| 4 vCPU |  |  |\n"
            "| 1 | 2 | 3 |"
        )

    def test_rowspan_in_trailing_column_pads_next_row(self) -> None:
        text = (
            '<table><tr><td>a</td><td rowspan="2">tall</td></tr>'
            "<tr><td>b</td></tr></table>"
        )
        assert flatten_html_tables(text) == (
            "| a | tall |\n| --- | --- |\n| b | tall |"
        )

    def test_pipe_in_cell_becomes_entity(self) -> None:
        text = "<table><tr><td>x | y</td><td>z</td></tr><tr><td>1</td><td>2</td></tr></table>"
        assert flatten_html_tables(text) == (
            "| x &#124; y | z |\n| --- | --- |\n| 1 | 2 |"
        )

    def test_pipe_in_cell_survives_compact_tables(self) -> None:
        # compact_tables runs right after this step and splits rows on "|"
        # without honouring backslash escapes; the entity must keep every
        # row at two columns or GFM parsers stop recognising the table.
        text = "<table><tr><td>x | y</td><td>z</td></tr><tr><td>1</td><td>2</td></tr></table>"
        compacted = compact_tables(flatten_html_tables(text))
        assert compacted == "| x &#124; y | z |\n| --- | --- |\n| 1 | 2 |"

    def test_br_and_whitespace_collapse_to_single_space(self) -> None:
        text = (
            "<table><tr><td>Host<br>Spec</td><td>CPU\n  Model</td></tr>"
            "<tr><td>1</td><td>2</td></tr></table>"
        )
        assert flatten_html_tables(text) == (
            "| Host Spec | CPU Model |\n| --- | --- |\n| 1 | 2 |"
        )

    def test_empty_table_left_untouched(self) -> None:
        text = "<table></table>"
        assert flatten_html_tables(text) == text

    def test_surrounding_prose_is_preserved(self) -> None:
        text = (
            "before\n\n"
            "<table><tr><td>a</td></tr><tr><td>b</td></tr></table>\n\n"
            "after"
        )
        assert flatten_html_tables(text) == (
            "before\n\n| a |\n| --- |\n| b |\n\nafter"
        )

    def test_multiple_tables_all_convert(self) -> None:
        table = "<table><tr><td>h</td></tr><tr><td>v</td></tr></table>"
        pipe = "| h |\n| --- |\n| v |"
        assert flatten_html_tables(f"{table}\n\n{table}") == f"{pipe}\n\n{pipe}"

    def test_pipe_tables_pass_through(self) -> None:
        text = "| a | b |\n| --- | --- |\n| 1 | 2 |"
        assert flatten_html_tables(text) == text

    def test_invalid_span_attribute_defaults_to_one(self) -> None:
        text = (
            '<table><tr><td rowspan="x">a</td><td>b</td></tr>'
            "<tr><td>c</td><td>d</td></tr></table>"
        )
        assert flatten_html_tables(text) == (
            "| a | b |\n| --- | --- |\n| c | d |"
        )

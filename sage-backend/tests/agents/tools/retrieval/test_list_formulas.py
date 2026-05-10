from agents.tools.retrieval.list_formulas import (
    _FORMULA_LINE_TEMPLATE,
    _NO_FORMULAS_MSG,
    Formula,
    _extract_formulas,
    _list_formulas_impl,
)

# =============================================================================
# Tests
# =============================================================================


class TestExtractFormulas:
    def test_empty_content_returns_empty(self) -> None:
        assert _extract_formulas("") == []

    def test_no_formulas_returns_empty(self) -> None:
        content = "# Heading\n\nplain paragraph text\n"

        assert _extract_formulas(content) == []

    def test_inline_block_math_against_dataclass(self) -> None:
        content = (
            "intro\n"                         # 1
            "\n"                              # 2
            "text with $$x=y$$ formula\n"     # 3
        )

        result = _extract_formulas(content)

        assert result == [
            Formula(line_number=3, end_line=3, text="$$x=y$$"),
        ]

    def test_multi_line_block_math_returns_span_and_normalized_text(self) -> None:
        content = (
            "intro\n"        # 1
            "\n"             # 2
            "$$\n"           # 3
            "f(x)\n"         # 4
            "= y\n"          # 5
            "+ z\n"          # 6
            "$$\n"           # 7
            "\n"             # 8
            "end\n"          # 9
        )

        result = _extract_formulas(content)

        assert result == [
            Formula(line_number=3, end_line=7, text="$$ f(x) = y + z $$"),
        ]

    def test_multiple_inline_block_math_in_same_paragraph(self) -> None:
        content = (
            "$$a=b$$ and $$c=d$$ here\n"  # 1
            "$$e=f$$ on next line\n"      # 2
        )

        result = _extract_formulas(content)

        assert result == [
            Formula(line_number=1, end_line=1, text="$$a=b$$"),
            Formula(line_number=1, end_line=1, text="$$c=d$$"),
            Formula(line_number=2, end_line=2, text="$$e=f$$"),
        ]

    def test_single_dollar_inline_math_is_ignored(self) -> None:
        content = "use $z$ alone and $$x=y$$ here\n"

        result = _extract_formulas(content)

        assert result == [
            Formula(line_number=1, end_line=1, text="$$x=y$$"),
        ]

    def test_fenced_code_block_formula_like_lines_are_ignored(self) -> None:
        content = (
            "# Top\n"                # 1
            "\n"                     # 2
            "```\n"                  # 3
            "$$fake=in=code$$\n"     # 4
            "```\n"                  # 5
            "\n"                     # 6
            "$$real=here$$ end\n"    # 7
        )

        result = _extract_formulas(content)

        assert result == [
            Formula(line_number=7, end_line=7, text="$$real=here$$"),
        ]

    def test_codespan_formula_like_text_is_ignored(self) -> None:
        content = (
            "para with $$valid=here$$ "             # part of line 1
            "and `$$inline_code$$` codespan\n"      # rest of line 1
        )

        result = _extract_formulas(content)

        assert result == [
            Formula(line_number=1, end_line=1, text="$$valid=here$$"),
        ]


class TestListFormulasImpl:
    def test_no_formulas_returns_message(self) -> None:
        assert _list_formulas_impl("plain text\nmore text\n") == _NO_FORMULAS_MSG

    def test_output_uses_template_with_span_and_normalized(self) -> None:
        content = (
            "intro $$a=b$$ here\n"   # 1
            "\n"                     # 2
            "$$\n"                   # 3
            "f(x)\n"                 # 4
            "= y\n"                  # 5
            "$$\n"                   # 6
        )

        result = _list_formulas_impl(content)

        expected = "\n".join(
            [
                _FORMULA_LINE_TEMPLATE.format(span="1", formula="$$a=b$$"),
                _FORMULA_LINE_TEMPLATE.format(span="3-6", formula="$$ f(x) = y $$"),
            ],
        )
        assert result == expected

from agents.tools.image.check_image import _build_system_prompt


class TestBuildSystemPrompt:
    def test_without_context_omits_context_block(self) -> None:
        result = _build_system_prompt(
            request="Is the equation visible?",
            return_description="Yes/No with reason",
            context="",
        )

        assert "<task>\nIs the equation visible?\n</task>" in result
        assert "<output_format>\nYes/No with reason\n</output_format>" in result
        assert "<context>" not in result

    def test_with_context_inserts_context_block(self) -> None:
        result = _build_system_prompt(
            request="Read the caption.",
            return_description="Quoted caption text.",
            context="Figure 3 shows the dataset distribution.",
        )

        assert (
            "<context>\nFigure 3 shows the dataset distribution.\n</context>"
            in result
        )

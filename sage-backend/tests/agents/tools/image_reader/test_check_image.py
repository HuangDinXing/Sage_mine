from agents.tools.image_reader.check_image import _build_system_prompt

# =============================================================================
# Tests
# =============================================================================


class TestBuildSystemPrompt:
    def test_without_context_omits_context_block(self) -> None:
        result = _build_system_prompt(
            request="Is the equation visible?",
            return_description="Yes/No with reason",
            context="",
        )

        expected = (
            "You are a thesis image reviewer. Analyze the provided image and respond to the check request.\n"
            "\n"
            "<task>\n"
            "Is the equation visible?\n"
            "</task>\n"
            "\n"
            "<output_format>\n"
            "Yes/No with reason\n"
            "</output_format>\n"
            "\n"
            "<guidelines>\n"
            "- Focus only on what is asked in the task\n"
            "- Be specific: mention exact text, positions, or elements observed\n"
            "- If something is unclear or not visible, state that explicitly\n"
            "- Keep response concise and factual\n"
            "</guidelines>"
        )
        assert result == expected

    def test_with_context_inserts_context_block(self) -> None:
        result = _build_system_prompt(
            request="Read the caption.",
            return_description="Quoted caption text.",
            context="Figure 3 shows the dataset distribution.",
        )

        expected = (
            "You are a thesis image reviewer. Analyze the provided image and respond to the check request.\n"
            "\n"
            "<task>\n"
            "Read the caption.\n"
            "</task>\n"
            "\n"
            "<context>\n"
            "Figure 3 shows the dataset distribution.\n"
            "</context>\n"
            "\n"
            "<output_format>\n"
            "Quoted caption text.\n"
            "</output_format>\n"
            "\n"
            "<guidelines>\n"
            "- Focus only on what is asked in the task\n"
            "- Be specific: mention exact text, positions, or elements observed\n"
            "- If something is unclear or not visible, state that explicitly\n"
            "- Keep response concise and factual\n"
            "</guidelines>"
        )
        assert result == expected

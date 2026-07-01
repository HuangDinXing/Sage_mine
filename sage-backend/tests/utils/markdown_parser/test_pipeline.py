"""Characterization tests for the pipes-and-filters pipeline runner.

``run_steps`` threads markdown through an ordered list of ``str -> str`` filters.
The contract a refactor must keep: steps run left-to-right, each sees the
previous step's output, and an empty pipeline is the identity.
"""

from utils.markdown_parser.pipeline import MarkdownStep, run_steps


class TestRunSteps:
    def test_steps_run_left_to_right(self) -> None:
        steps: list[MarkdownStep] = [
            lambda s: s + "a",
            lambda s: s + "b",
            lambda s: s + "c",
        ]
        assert run_steps("", steps) == "abc"

    def test_each_step_sees_previous_output(self) -> None:
        steps: list[MarkdownStep] = [
            lambda s: s.strip(),
            lambda s: s.upper(),
            lambda s: s.replace(" ", "_"),
        ]
        assert run_steps("  a b  ", steps) == "A_B"

    def test_empty_pipeline_is_identity(self) -> None:
        assert run_steps("unchanged", []) == "unchanged"

    def test_single_step(self) -> None:
        assert run_steps("x", [lambda s: s * 3]) == "xxx"

"""Characterization tests for repair_wrapped_links.

Locks the current behavior so a refactor can't silently change it: a labelled
DOI/URL running to end of line gets its wrap-injected spaces stripped, and
nothing else is touched.
"""

from utils.markdown_parser.steps.links import (
    repair_wrapped_links,
    unwrap_url_links,
)


class TestRepairWrappedLinks:
    def test_doi_with_injected_space_is_joined(self) -> None:
        text = "- [4] ... DOI: 10.5555/j.example.2024.1 23456."
        assert repair_wrapped_links(text) == (
            "- [4] ... DOI: 10.5555/j.example.2024.123456."
        )

    def test_available_url_with_injected_space_is_joined(self) -> None:
        text = "[Online]. Available: https://example.com/forum?id=abc12 3def"
        assert repair_wrapped_links(text) == (
            "[Online]. Available: https://example.com/forum?id=abc123def"
        )

    def test_intact_doi_is_unchanged(self) -> None:
        text = "DOI: 10.5555/example_a_00638."
        assert repair_wrapped_links(text) == text

    def test_url_label_variant_lowercase_and_no_space_colon(self) -> None:
        text = "url:https://a.example/x y z"
        assert repair_wrapped_links(text) == "url:https://a.example/xyz"

    def test_bare_url_without_label_is_left_alone(self) -> None:
        # No DOI/Available/URL label and the wrap is not after a dot -> prose after
        # a bare URL must not be glued together.
        text = "see https://a.example/foo bar baz"
        assert repair_wrapped_links(text) == text

    def test_bare_url_dot_wrap_is_joined_but_trailing_prose_is_kept(self) -> None:
        text = (
            'Vendor, "Sample browser." '
            "https://data.example. org/, 2026. [Online]."
        )
        assert repair_wrapped_links(text) == (
            'Vendor, "Sample browser." '
            "https://data.example.org/, 2026. [Online]."
        )

    def test_bare_url_dot_before_uppercase_prose_is_not_joined(self) -> None:
        # A sentence resuming after the URL starts uppercase, not a lowercase tld.
        text = "See https://a.example/page. Next sentence follows."
        assert repair_wrapped_links(text) == text

    def test_repair_is_per_line(self) -> None:
        # The link is repaired only up to its own line end; the next line stands
        # on its own.
        text = "DOI: 10.1000/x y z\nnext line stays apart"
        assert repair_wrapped_links(text) == "DOI: 10.1000/xyz\nnext line stays apart"

    def test_multiline_only_link_lines_change(self) -> None:
        text = (
            "- [1] Foo bar.\n"
            "- [2] Baz. DOI: 10.5555/j.x.2024.1 23.\n"
            "- [3] Plain text with spaces.\n"
        )
        expected = (
            "- [1] Foo bar.\n"
            "- [2] Baz. DOI: 10.5555/j.x.2024.123.\n"
            "- [3] Plain text with spaces.\n"
        )
        assert repair_wrapped_links(text) == expected


class TestUnwrapUrlLinks:
    def test_prose_link_keeps_only_text(self) -> None:
        text = "see [Sample browser](https://data.example.org/) here"
        assert unwrap_url_links(text) == "see Sample browser here"

    def test_url_as_text_link_becomes_plain_url(self) -> None:
        text = "[https://doi.org/10.5555/x](https://doi.org/10.5555/x)"
        assert unwrap_url_links(text) == "https://doi.org/10.5555/x"

    def test_image_is_left_intact(self) -> None:
        text = "![圖 1: 架構](files/images/a.png)"
        assert unwrap_url_links(text) == text

    def test_plain_url_without_link_syntax_is_untouched(self) -> None:
        text = "https://www.example.org/sample/, 2020."
        assert unwrap_url_links(text) == text

    def test_non_url_link_target_is_untouched(self) -> None:
        # Only URL-scheme targets are unwrapped; a bare/anchor target is left alone.
        text = "[section](#intro)"
        assert unwrap_url_links(text) == text

    def test_mailto_link_is_unwrapped(self) -> None:
        assert unwrap_url_links("[a@b.com](mailto:a@b.com)") == "a@b.com"

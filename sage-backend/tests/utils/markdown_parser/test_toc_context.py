"""Tests for the shared TOC-reconstruction helpers in toc.context.

These lock the placeholder-restore contract both backends depend on:
- ``_strip_redundant_toc_heading``: drop a backend title heading that duplicates
  the reconstructed TOC's own ``## 目錄`` (moved here from the marker parser);
- ``restore_toc_blocks``: swap each placeholder token for its rebuilt list, with
  the marker-only redundant-heading strip gated behind a flag.
These helpers are pure (no PDF / no backend import), so they run fast.
"""

from utils.markdown_parser.toc.context import (
    _strip_redundant_toc_heading,
    restore_toc_blocks,
)

PLACEHOLDER = "TOCPLACEHOLDER0"
TOC_MD = "## 目錄\n\n- a\n- b\n"


class TestStripRedundantTocHeading:
    def test_duplicate_title_before_token_is_removed(self) -> None:
        content = f"# 目錄\n\n{PLACEHOLDER}"
        assert _strip_redundant_toc_heading(content, PLACEHOLDER, TOC_MD) == PLACEHOLDER

    def test_non_matching_title_is_kept(self) -> None:
        content = f"# 摘要\n\n{PLACEHOLDER}"
        assert _strip_redundant_toc_heading(content, PLACEHOLDER, TOC_MD) == content

    def test_no_preceding_heading_is_noop(self) -> None:
        content = f"some paragraph\n\n{PLACEHOLDER}"
        assert _strip_redundant_toc_heading(content, PLACEHOLDER, TOC_MD) == content

    def test_reconstruction_without_title_heading_is_noop(self) -> None:
        # toc_markdown that doesn't start with a heading -> nothing to dedupe.
        content = f"# 目錄\n\n{PLACEHOLDER}"
        assert _strip_redundant_toc_heading(content, PLACEHOLDER, "- a\n- b\n") == content

    def test_only_the_adjacent_heading_is_removed(self) -> None:
        content = f"# 目錄\n\nbody\n\n# 目錄\n\n{PLACEHOLDER}"
        # The earlier "# 目錄" (not adjacent to the token) is preserved.
        assert _strip_redundant_toc_heading(content, PLACEHOLDER, TOC_MD) == (
            f"# 目錄\n\nbody\n\n{PLACEHOLDER}"
        )


class TestRestoreTocBlocks:
    def test_token_is_swapped_for_reconstruction(self) -> None:
        content = f"intro\n\n{PLACEHOLDER}\n\nrest"
        blocks = {PLACEHOLDER: TOC_MD}
        assert restore_toc_blocks(content, blocks) == f"intro\n\n{TOC_MD}\n\nrest"

    def test_strip_redundant_heading_drops_duplicate_title(self) -> None:
        # marker segments the TOC page title into a heading; with the flag on, the
        # "# 目錄" right before the token is dropped so the rebuild's own title wins.
        content = f"# 目錄\n\n{PLACEHOLDER}"
        blocks = {PLACEHOLDER: TOC_MD}
        assert restore_toc_blocks(content, blocks, strip_redundant_heading=True) == TOC_MD

    def test_without_flag_the_backend_heading_is_kept(self) -> None:
        content = f"# 目錄\n\n{PLACEHOLDER}"
        blocks = {PLACEHOLDER: TOC_MD}
        assert restore_toc_blocks(content, blocks) == f"# 目錄\n\n{TOC_MD}"

    def test_multiple_tokens_all_restored(self) -> None:
        blocks = {"TOCPLACEHOLDER0": "## 目錄\n\n- a\n", "TOCPLACEHOLDER1": "- b\n"}
        content = "TOCPLACEHOLDER0\n\nmid\n\nTOCPLACEHOLDER1"
        assert restore_toc_blocks(content, blocks) == "## 目錄\n\n- a\n\n\nmid\n\n- b\n"

    def test_no_tokens_is_noop(self) -> None:
        assert restore_toc_blocks("unchanged", {}) == "unchanged"

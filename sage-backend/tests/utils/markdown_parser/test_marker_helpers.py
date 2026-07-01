"""Characterization tests for marker-specific pure helpers.

Importing the marker parser pulls in marker/surya and installs its monkeypatches
(kept in marker_patches, imported for side effects), but these helpers are pure
and worth locking before any refactor:
- ``_containment``: bbox overlap fraction used to match a figure to its raster;
- the markdownify escape override: keep ``_``/``*`` raw (DOIs, template vars).
"""

import markdownify
import pytest
from marker.renderers.markdown import MarkdownRenderer

from utils.markdown_parser.backends.marker import _containment


class TestContainment:
    def test_fully_inside_is_one(self) -> None:
        assert _containment((1, 1, 2, 2), (0, 0, 10, 10)) == pytest.approx(1.0)

    def test_no_overlap_is_zero(self) -> None:
        assert _containment((20, 20, 21, 21), (0, 0, 10, 10)) == pytest.approx(0.0)

    def test_partial_overlap_fraction(self) -> None:
        # inner area 4; intersection with outer is (1,1,2,2) = area 1 -> 0.25.
        assert _containment((0, 0, 2, 2), (1, 1, 10, 10)) == pytest.approx(0.25)

    def test_zero_area_inner_is_zero(self) -> None:
        assert _containment((5, 5, 5, 5), (0, 0, 10, 10)) == pytest.approx(0.0)


class TestEscapeOverride:
    """The override is installed on the Markdownify class at import time, so a
    real md_cls instance from the marker renderer exercises the patched escape.
    """

    def test_underscores_and_asterisks_are_kept_raw(self) -> None:
        md = MarkdownRenderer().md_cls
        assert md.escape("sample_a_00638 *x*", set()) == "sample_a_00638 *x*"

    def test_options_are_restored_after_call(self) -> None:
        md = MarkdownRenderer().md_cls
        md.escape("a_b", set())
        assert md.options["escape_underscores"] is True
        assert md.options["escape_asterisks"] is True

    def test_vanilla_markdownify_would_escape(self) -> None:
        # Independent proof the override is meaningful: stock markdownify with the
        # same options injects the backslashes our override suppresses.
        vanilla = markdownify.MarkdownConverter(
            escape_underscores=True,
            escape_asterisks=True,
            escape_misc=False,
        )
        assert vanilla.escape("a_b*c", set()) == r"a\_b\*c"  # type: ignore[attr-defined]

"""Remove spaces a backend inserted inside CJK words at line wraps.

When a Chinese word straddles a line break in the PDF, the text layer holds its
two halves on separate physical lines. marker (like most extractors) joins
wrapped lines with a *single* space -- correct for Latin, wrong for CJK, where no
space belongs between characters -- yielding a split word ("精確 率"). Chinese
never uses an inter-character space, so dropping a lone space between two CJK
characters is safe.

Only a single space is collapsed: a wrap join is always exactly one space, so a
run of 2+ spaces between two CJK characters is deliberate (e.g. table cell
alignment padding, which anyway sits next to a "|", never between two CJK chars)
and is left alone, as are spaces touching Latin or digits.
"""

from __future__ import annotations

import re

# Codepoint ranges of CJK characters that never take an inter-character space.
_CJK_RANGES = (
    (0x3001, 0x303F),  # CJK symbols and punctuation
    (0x3400, 0x4DBF),  # CJK Unified Ideographs Extension A
    (0x4E00, 0x9FFF),  # CJK Unified Ideographs
    (0xFF01, 0xFF60),  # Fullwidth ASCII variants and punctuation
    (0xFFE0, 0xFFE6),  # Fullwidth signs
)
_CJK_CLASS = "".join(f"{chr(lo)}-{chr(hi)}" for lo, hi in _CJK_RANGES)
# A *single* space between two CJK characters (a wrap join); a 2+ space run is
# deliberate (e.g. alignment padding) and is left alone.
_CJK_WRAP_SPACE = re.compile(rf"(?<=[{_CJK_CLASS}])[ \t](?=[{_CJK_CLASS}])")


def collapse_cjk_wrap_spaces(markdown: str) -> str:
    return _CJK_WRAP_SPACE.sub("", markdown)

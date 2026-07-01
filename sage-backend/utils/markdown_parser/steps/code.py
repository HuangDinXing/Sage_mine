"""Clean up code/prompt regions marker mis-renders as prose.

marker's layout model does not recognise the appendix's verbatim prompt listings
as code, so it applies prose formatting to them. Two artifacts are safe to undo
as post-processing (a full code-block reconstruction would still need an LLM,
which the pipeline deliberately avoids):

* a prompt line that is itself a Markdown comment (e.g. ``# Role``) gets promoted
  to a heading -> ``## # Role``. A real heading's own text never starts with a
  ``#``, so we strip the spurious heading marker, restoring the literal line.
* the thesis typesets long listing lines with a wrap arrow (U+21AA) in the
  margin; it extracts as noise, so we drop it (along with any list bullet it
  leaves empty).
"""

from __future__ import annotations

import re

# A heading whose own text starts with '#': marker promoted a literal "# X" line.
_PROMOTED_HASH_HEADING = re.compile(r"(?m)^#{1,6}[ \t]+(#.*)$")
# The line-wrap continuation arrow (rightwards arrow with hook) the listing draws.
_CONTINUATION_ARROW = chr(0x21AA)
_ARROW_WITH_PADDING = re.compile(rf"[ \t]*{_CONTINUATION_ARROW}[ \t]*")
_EMPTY_AFTER_STRIP = {"", "-", "*"}


def unwrap_promoted_code_headings(markdown: str) -> str:
    return _PROMOTED_HASH_HEADING.sub(r"\1", markdown)


def strip_continuation_arrows(markdown: str) -> str:
    out: list[str] = []
    for line in markdown.split("\n"):
        if _CONTINUATION_ARROW not in line:
            out.append(line)
            continue
        cleaned = _ARROW_WITH_PADDING.sub(" ", line).rstrip()
        if cleaned.strip() in _EMPTY_AFTER_STRIP:
            continue
        out.append(cleaned)
    return "\n".join(out)

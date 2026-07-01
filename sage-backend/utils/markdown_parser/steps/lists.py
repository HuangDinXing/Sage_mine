"""Drop a bullet the backend stacked on a line that already carries its own marker.

The layout models tag every list item as a bullet, so a line already beginning
with its own enumerator comes back doubled: ``- 1. 蒐集…`` (numbered list) or
``- [1] J. Lin…`` (a reference entry). The marker is already in the text, so we
strip the injected bullet — no renumbering. ``3.1`` (no space after the first dot)
stays untouched, left for the heading pass. ``- [ ]`` / ``- [x]`` (task lists) and
``- [text](url)`` (links) don't match: the brackets must wrap digits.
"""

from __future__ import annotations

import re

# An injected bullet in front of a line's own marker: "1." / "2)" / "[3]".
_BULLETED_MARKER = re.compile(r"^(\s*)[-*]\s+((?:\d+[.)]|\[\d+\])\s+\S.*)$")


def restore_ordered_lists(markdown: str) -> str:
    out: list[str] = []
    for line in markdown.split("\n"):
        match = _BULLETED_MARKER.match(line)
        out.append(f"{match.group(1)}{match.group(2)}" if match else line)
    return "\n".join(out)

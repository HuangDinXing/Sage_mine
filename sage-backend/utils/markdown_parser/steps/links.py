"""Repair URLs and DOIs that a line-wrap split with a spurious space.

When a URL or DOI wraps across two physical lines in the PDF, docling joins the
two lines with a space — but URLs and DOIs contain no spaces, so the join corrupts
them, e.g. ``10.5555/j.example.2024.1 23456`` or
``https://example.com/c ontext-rot``.

A labelled link (``DOI:`` / ``Available:`` / ``URL:`` / bare ``http(s)://`` after a
label) is the last thing on its line, so we strip all whitespace from that trailing
span. A *bare* URL has no label, so we can't assume the line tail is all link — but
a wrap that lands right after a dot (``example. org/``) is unambiguous: a real URL
never contains ``. `` and prose never resumes lowercase mid-domain, so we rejoin
only that case.

``unwrap_url_links`` strips the URL from an inline link, keeping only the visible
text (``[顯示文字](https://…)`` -> ``顯示文字``): the output should carry no clickable
links. A PDF hyperlink sits *over* display text (docling may emit it as a link;
Word hyperlinks always do), and we want the text, not the target. Images
(``![alt](…)``) are left intact.
"""

from __future__ import annotations

import re

# A DOI/URL link introduced by an explicit label and running to end of line.
# Requiring the label keeps us from joining a bare URL that is followed by prose;
# in a bibliography the labelled link is the last thing on the line.
_LINK_TAIL = re.compile(
    r"((?:DOI|doi|Available|available|URL|url)\s*:?\s*)"
    r"((?:https?://|10\.\d{4,}/)\S.*)$",
    re.MULTILINE,
)
# A bare URL whose wrap landed just after a dot: ".<space><tld-or-label>/.". The
# ">=2 lowercase letters then / or ." shape excludes prose (", 2026", "[Online]").
_BARE_URL_DOT_WRAP = re.compile(r"(https?://\S*\.)[ \t]+([a-z]{2,}[/.]\S*)")
_WS = re.compile(r"\s+")
# An inline link whose target is a URL: [text](https://…). The (?<!!) keeps image
# syntax (![alt](…)) intact; restricting the target to a URL scheme avoids touching
# any non-URL bracket construct.
_INLINE_URL_LINK = re.compile(
    r"(?<!!)\[([^\]]+)\]\((?:https?://|mailto:|ftp://|tel:)[^)]*\)",
)


def _strip_tail(match: re.Match[str]) -> str:
    label = match.group(1)
    link = match.group(2)
    return label + _WS.sub("", link)


def repair_wrapped_links(markdown: str) -> str:
    markdown = _LINK_TAIL.sub(_strip_tail, markdown)
    return _BARE_URL_DOT_WRAP.sub(r"\1\2", markdown)


def unwrap_url_links(markdown: str) -> str:
    return _INLINE_URL_LINK.sub(r"\1", markdown)

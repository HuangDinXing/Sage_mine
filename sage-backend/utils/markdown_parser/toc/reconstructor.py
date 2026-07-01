"""Rebuild a clean Markdown TOC from a PDF page's text layer (see CONVERSION_ISSUES.md).

The backends detect the TOC page but garble it through table recognition. The
text layer is clean: each entry's number/title/dots/page are spans on a shared
baseline, and depth is encoded by the section numbering (3.4.1 -> depth 3). We
rebuild a nested list from those spans; reconstruct_toc_markdown returns None to
signal the caller to fall back to normal rendering.
"""

from __future__ import annotations

import re
from statistics import median
from typing import Any

import pymupdf

# A text line / parsed TOC entry: heterogeneous values, so kept as dict[str, Any].
_Row = dict[str, Any]

# Trailing dot leaders: ". . .", an ellipsis, full-width dots, or plain spaces.
_DOT_LEADER = re.compile(r"[.·…．\s]{2,}$")
# A section number: 1 / 1.1 / 3.4.1 (optionally trailing dot).
_NUM_DOTTED = re.compile(r"^\d+(?:\.\d+)*\.?$")
_PAGE_ROMAN = re.compile(r"^[ivxlcdm]+$", re.IGNORECASE)
_PAGE_ARABIC = re.compile(r"^\d+$")
# Known TOC page titles, used only to pick the heading text.
_TOC_TITLES = ("目錄", "目录", "table of contents", "contents")

# Minimum entries before we trust the reconstruction (else: fall back).
_MIN_ENTRIES = 3


def _is_dots(text: str) -> bool:
    return bool(text) and set(text) <= set(". ·…．")


# CJK numerals that can lead a chapter TOC entry ("一、緒論", "十二、結論").
_CJK_NUMERALS = set("一二三四五六七八九十百千零兩")
# A 、 dropped by a broken font mapping leaves a blank at least this fraction of a
# glyph's advance; a smaller gap is ordinary inter-character spacing.
_SEPARATOR_GAP_RATIO = 0.3


def _join_line_chars(chars: list[_Row]) -> str:
    # Some CJK fonts (e.g. DFKaiShu) lack a ToUnicode entry for 、, so "一、緒論"
    # extracts as "一緒論" with a glyph-width blank; restore the 、 when detectable.
    text = "".join(c["c"] for c in chars)
    insert_at = _dropped_separator_index(chars)
    if insert_at is not None:
        text = f"{text[:insert_at]}、{text[insert_at:]}"
    return text.strip()


def _dropped_separator_index(chars: list[_Row]) -> int | None:
    # Index after a leading CJK-numeral run if the next glyph sits a glyph-width gap
    # away (the missing 、's blank). Keys on geometry, so "一些方法" isn't touched.
    if not chars or chars[0]["c"] not in _CJK_NUMERALS:
        return None
    i = 0
    while i < len(chars) and chars[i]["c"] in _CJK_NUMERALS:
        i += 1
    if i >= len(chars) or chars[i]["c"] == "、":
        return None
    median_width = median(c["bbox"][2] - c["bbox"][0] for c in chars)
    gap = chars[i]["bbox"][0] - chars[i - 1]["bbox"][2]
    return i if gap > median_width * _SEPARATOR_GAP_RATIO else None


def _extract_lines(page: pymupdf.Page) -> list[_Row]:
    lines: list[_Row] = []
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            chars = [c for span in line["spans"] for c in span.get("chars", [])]
            text = _join_line_chars(chars)
            if not text:
                continue
            x0, y0, x1, y1 = line["bbox"]
            lines.append({"x0": x0, "x1": x1, "y": (y0 + y1) / 2, "text": text})
    return lines


def _group_rows(lines: list[_Row], y_tol: float = 6.0) -> list[list[_Row]]:
    """Group spans into rows by shared baseline (number/title baselines differ ~1px)."""
    rows: list[list[_Row]] = []
    used = [False] * len(lines)
    order = sorted(range(len(lines)), key=lambda i: lines[i]["y"])
    for i in order:
        if used[i]:
            continue
        group = [lines[i]]
        used[i] = True
        for j in order:
            if not used[j] and abs(lines[j]["y"] - lines[i]["y"]) <= y_tol:
                group.append(lines[j])
                used[j] = True
        group.sort(key=lambda c: c["x0"])
        rows.append(group)
    rows.sort(key=lambda g: min(c["y"] for c in g))
    return rows


def _parse_entry(cells: list[_Row], page_width: float) -> _Row | None:
    """Turn one row of spans into {number, title, page, level} or None to skip."""
    cells = [c for c in cells if not _is_dots(c["text"])]
    if not cells:
        return None
    tokens = [c["text"] for c in cells]

    # Page number = right-aligned final token that looks like a page number.
    page = ""
    if (_PAGE_ARABIC.match(tokens[-1]) or _PAGE_ROMAN.match(tokens[-1])) and cells[
        -1
    ]["x0"] > page_width * 0.7:
        page = tokens[-1]
        tokens, cells = tokens[:-1], cells[:-1]
    if not tokens:
        return None

    # Leading section number (1 / 1.1 / 3.4.1).
    number = ""
    if _NUM_DOTTED.match(tokens[0]):
        number = tokens[0].rstrip(".")
        tokens, cells = tokens[1:], cells[1:]

    title = _DOT_LEADER.sub("", " ".join(tokens).strip()).strip()

    # depth = dot count ("3.4.1" -> 3); no-number entries (chapter / front matter) are top level.
    level = number.count(".") + 1 if number else 1

    if not title and not number:
        return None
    return {"number": number, "title": title, "page": page, "level": level}


def _is_cjk(ch: str) -> bool:
    # CJK Unified (incl. Ext-A) and the fullwidth/halfwidth block.
    return bool(ch) and (
        "\u3400" <= ch <= "\u9fff" or "\uff00" <= ch <= "\uffef"
    )


def _join_wrapped_title(head: str, tail: str) -> str:
    # A hyphen at the wrap point is a soft hyphen from justification (Tol-|erance);
    # CJK never takes an inter-character space, Latin fragments keep one.
    if head.endswith("-") and tail[:1].isascii() and tail[:1].isalpha():
        return head[:-1] + tail
    if _is_cjk(head[-1:]) or _is_cjk(tail[:1]):
        return head + tail
    return f"{head} {tail}"


def _merge_continuations(entries: list[_Row]) -> list[_Row]:
    # A numbered entry with no page number wrapped: its page (and title tail) are on
    # the next, number-less line. A number-less entry after a page-less numbered one
    # is that tail. Front matter (no number) can't absorb its neighbour this way.
    merged: list[_Row] = []
    for entry in entries:
        prev = merged[-1] if merged else None
        if prev and prev["number"] and not prev["page"] and not entry["number"]:
            prev["title"] = _join_wrapped_title(prev["title"], entry["title"])
            prev["page"] = entry["page"]
        else:
            merged.append(entry)
    return merged


def _find_heading(lines: list[_Row]) -> tuple[str, list[_Row], bool]:
    # Exact match (not substring), so 圖目錄/表目錄 and the 目錄-self-ref stay as
    # entries. found=False on a continuation page (no title line) -> caller must
    # not emit the defaulted "目錄" as a duplicate heading.
    heading = "目錄"
    remaining: list[_Row] = []
    found = False
    for line in sorted(lines, key=lambda ln: ln["y"]):
        text = line["text"].strip()
        if not found and text.lower() in _TOC_TITLES:
            heading = text
            found = True
            continue
        remaining.append(line)
    return heading, remaining, found


def reconstruct_toc_markdown(
    pdf_path: str,
    page_index: int = 0,
    *,
    include_page_numbers: bool = False,
    include_title: bool = True,
) -> str | None:
    """Rebuild a TOC page as a nested Markdown list, or None to signal fallback.

    include_title emits a ``## 目錄`` heading only when the page has its own title
    line; docling passes False (it renders the page title itself).
    """
    try:
        with pymupdf.open(pdf_path) as doc:
            if page_index >= doc.page_count:
                return None
            page = doc[page_index]
            page_height = page.rect.height
            page_width = page.rect.width
            lines = _extract_lines(page)
    except Exception:
        return None

    if not lines:
        return None

    # Drop the page footer (e.g. the TOC page's own page number "iv").
    lines = [ln for ln in lines if ln["y"] < page_height - 60]
    heading, body, title_found = _find_heading(lines)

    rows = _group_rows(body)
    entries = [e for e in (_parse_entry(r, page_width) for r in rows) if e]
    if len(entries) < _MIN_ENTRIES:
        return None
    entries = _merge_continuations(entries)

    # Emit the title only when the page has its own (continuation pages don't).
    out = [f"## {heading}", ""] if (include_title and title_found) else []
    for entry in entries:
        indent = "  " * (entry["level"] - 1)
        label = (
            f"{entry['number']} {entry['title']}".strip()
            if entry["number"]
            else entry["title"]
        )
        if include_page_numbers and entry["page"]:
            out.append(f"{indent}- {label} … {entry['page']}")
        else:
            out.append(f"{indent}- {label}")
    return "\n".join(out) + "\n"

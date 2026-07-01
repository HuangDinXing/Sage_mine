"""Pipes-and-filters for markdown post-processing: each backend declares an ordered
list of ``str -> str`` steps and run_steps threads the text through them.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

MarkdownStep = Callable[[str], str]


def run_steps(content: str, steps: Iterable[MarkdownStep]) -> str:
    for step in steps:
        content = step(content)
    return content

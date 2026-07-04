from typing import Any

import mistune
from mistune.plugins import PluginRef

from ._line_tracking import line_tracking


def parse_blocks(
    content: str,
    *plugins: PluginRef,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse thesis markdown into block tokens plus the source lines.

    ``line_tracking`` is always registered last — parsers added after it would
    not be wrapped, so every plugin passed here gets ``_line`` on its tokens.
    Returns ``([], [])`` when the content is empty or parses to a bare string.
    """
    if not content:
        return [], []

    all_plugins: list[PluginRef] = [*plugins, line_tracking]
    markdown = mistune.create_markdown(renderer=None, plugins=all_plugins)
    tokens, _ = markdown.parse(content)

    if isinstance(tokens, str):
        return [], []

    return tokens, content.splitlines()

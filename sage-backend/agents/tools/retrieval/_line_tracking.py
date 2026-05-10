from collections.abc import Callable
from re import Match

import mistune

_ParseFn = Callable[[Match[str], mistune.BlockState], int | None]


class _LineTrackingBlockState(mistune.BlockState):
    """BlockState subclass that records source line numbers on new paragraphs.

    Paragraphs bypass ``BlockParser._methods`` (they are appended directly via
    ``add_paragraph``), so the parse-function wrapping below cannot reach
    them. Capturing the cursor at first append per paragraph fills the gap.
    """

    def add_paragraph(self, text: str) -> None:
        last = self.last_token()
        is_new = not last or last.get("type") != "paragraph"
        line_no = (
            self.src.count("\n", 0, self.cursor) + 1 if is_new else None
        )

        super().add_paragraph(text)

        if is_new and line_no is not None:
            tail = self.last_token()
            if tail and tail.get("type") == "paragraph":
                tail.setdefault("_line", line_no)


def line_tracking(md: mistune.Markdown) -> None:
    """Plugin that records 1-based source line numbers on every block token.

    Wraps every parse function currently registered on ``md.block`` and swaps
    in a ``BlockState`` subclass that also tracks paragraph line numbers.
    After parsing, every block token carries a ``_line`` field; downstream
    code may filter by ``"_line" in token`` for tokens that do not flow
    through these paths (e.g. setext headings, which replace the preceding
    paragraph in place).

    Must be registered AFTER any other plugin whose tokens need tracking,
    e.g. ``plugins=["table", line_tracking]`` — parsers added after this
    plugin will not be wrapped.
    """
    md.block.state_cls = _LineTrackingBlockState

    for name in list(md.block._methods.keys()):  # noqa: SLF001
        md.block._methods[name] = _wrap(md.block._methods[name])  # noqa: SLF001


def _wrap(original: _ParseFn) -> _ParseFn:
    def fn(m: Match[str], state: mistune.BlockState) -> int | None:
        line_no = state.src.count("\n", 0, m.start()) + 1
        before = len(state.tokens)
        result = original(m, state)

        for tok in state.tokens[before:]:
            tok.setdefault("_line", line_no)

        return result

    return fn

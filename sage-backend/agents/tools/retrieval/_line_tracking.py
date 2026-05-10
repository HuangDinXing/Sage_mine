from collections.abc import Callable
from re import Match

import mistune

_ParseFn = Callable[[Match[str], mistune.BlockState], int | None]


def line_tracking(md: mistune.Markdown) -> None:
    """Plugin that records 1-based source line numbers on every block token.

    Wraps every parse function currently registered on ``md.block`` so that
    after the parser runs, each newly appended token gets a ``_line`` field
    holding the 1-based line number where its match starts.

    Must be registered AFTER any other plugin whose tokens need tracking, e.g.
    ``plugins=["table", line_tracking]`` — parsers added after this plugin
    will not be wrapped.

    Tokens that are not appended via ``state.append_token`` (e.g. setext
    headings, which replace the preceding paragraph in place) will not
    receive ``_line``; downstream code should filter by ``"_line" in token``.
    """
    block = md.block

    for name in list(block._methods.keys()):  # noqa: SLF001
        block._methods[name] = _wrap(block._methods[name])  # noqa: SLF001


def _wrap(original: _ParseFn) -> _ParseFn:
    def fn(m: Match[str], state: mistune.BlockState) -> int | None:
        line_no = state.src.count("\n", 0, m.start()) + 1
        before = len(state.tokens)
        result = original(m, state)

        for tok in state.tokens[before:]:
            tok.setdefault("_line", line_no)

        return result

    return fn

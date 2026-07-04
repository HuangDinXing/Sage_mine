"""Summarization middleware that notifies an observer when it summarizes.

`SummarizationMiddleware.before_model` returns None when nothing happened and
a state update when a summary replaced older messages. This subclass forwards
that signal to a callback so state whose validity depends on those messages
still being present (e.g. `DedupToolCallsMiddleware`'s seen-set) can reset.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from langchain.agents.middleware.summarization import SummarizationMiddleware

if TYPE_CHECKING:
    from collections.abc import Callable

    from langchain.agents.middleware.types import AgentState
    from langgraph.runtime import Runtime


class NotifyingSummarizationMiddleware(SummarizationMiddleware):
    def __init__(
        self,
        *args: Any,
        on_summarize: Callable[[], None],
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        self._on_summarize = on_summarize

    @override
    def before_model(
        self,
        state: AgentState[Any],
        runtime: Runtime[Any],
    ) -> dict[str, Any] | None:
        result = super().before_model(state, runtime)
        if result is not None:
            self._on_summarize()
        return result

    @override
    async def abefore_model(
        self,
        state: AgentState[Any],
        runtime: Runtime[Any],
    ) -> dict[str, Any] | None:
        result = await super().abefore_model(state, runtime)
        if result is not None:
            self._on_summarize()
        return result

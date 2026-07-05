"""Tests for NotifyingSummarizationMiddleware's observer signal.

The parent's summarization pipeline (token counting, cutoff, summary model
call) is upstream behavior; these tests pin only the contract this subclass
adds: the callback fires exactly when `before_model` reports a summarization
(a non-None state update) and never otherwise.
"""

from typing import Any
from unittest.mock import MagicMock, patch

from langchain.agents.middleware.summarization import SummarizationMiddleware

from agents.middleware.summarization import NotifyingSummarizationMiddleware

_SUMMARY_UPDATE = {"messages": ["summary"]}


def _make_middleware(on_summarize: Any) -> NotifyingSummarizationMiddleware:
    return NotifyingSummarizationMiddleware(
        model=MagicMock(),
        trigger=("tokens", 1000),
        keep=("messages", 6),
        trim_tokens_to_summarize=None,
        on_summarize=on_summarize,
    )


class TestNotifyingSummarizationMiddleware:
    def test_callback_fires_when_summarization_happens(self) -> None:
        calls: list[str] = []
        middleware = _make_middleware(lambda: calls.append("fired"))

        with patch.object(
            SummarizationMiddleware,
            "before_model",
            return_value=_SUMMARY_UPDATE,
        ):
            result = middleware.before_model(MagicMock(), MagicMock())

        assert result == _SUMMARY_UPDATE
        assert calls == ["fired"]

    def test_callback_silent_when_no_summarization(self) -> None:
        calls: list[str] = []
        middleware = _make_middleware(lambda: calls.append("fired"))

        with patch.object(
            SummarizationMiddleware,
            "before_model",
            return_value=None,
        ):
            result = middleware.before_model(MagicMock(), MagicMock())

        assert result is None
        assert calls == []

    async def test_async_callback_fires_when_summarization_happens(self) -> None:
        calls: list[str] = []
        middleware = _make_middleware(lambda: calls.append("fired"))

        async def fake_abefore_model(*_: Any, **__: Any) -> dict[str, Any]:
            return _SUMMARY_UPDATE

        with patch.object(
            SummarizationMiddleware,
            "abefore_model",
            new=fake_abefore_model,
        ):
            result = await middleware.abefore_model(MagicMock(), MagicMock())

        assert result == _SUMMARY_UPDATE
        assert calls == ["fired"]

from typing import Any

import pytest
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import ToolMessage

from agents.middleware.tool_dedup import DedupToolCallsMiddleware

_REAL_RESULT = "real result"


def _request(name: str, args: dict[str, Any], call_id: str = "call-1") -> ToolCallRequest:
    return ToolCallRequest(
        tool_call={"name": name, "args": args, "id": call_id},
        tool=None,
        state={},
        runtime=None,  # type: ignore[arg-type]
    )


async def _echo_handler(request: ToolCallRequest) -> ToolMessage:
    return ToolMessage(
        content=_REAL_RESULT,
        tool_call_id=request.tool_call["id"] or "",
        name=request.tool_call["name"],
    )


class TestDedupToolCallsMiddleware:
    async def test_second_identical_call_returns_pointer(self) -> None:
        middleware = DedupToolCallsMiddleware(tool_names=["grep"])
        request = _request("grep", {"pattern": r"\[\d+\]"})

        first = await middleware.awrap_tool_call(request, _echo_handler)
        second = await middleware.awrap_tool_call(request, _echo_handler)

        assert isinstance(first, ToolMessage)
        assert first.content == _REAL_RESULT
        assert isinstance(second, ToolMessage)
        assert "Duplicate tool call" in str(second.content)

    async def test_different_args_both_execute(self) -> None:
        middleware = DedupToolCallsMiddleware(tool_names=["grep"])

        first = await middleware.awrap_tool_call(
            _request("grep", {"pattern": "alpha"}),
            _echo_handler,
        )
        second = await middleware.awrap_tool_call(
            _request("grep", {"pattern": "beta"}),
            _echo_handler,
        )

        assert isinstance(first, ToolMessage)
        assert isinstance(second, ToolMessage)
        assert first.content == _REAL_RESULT
        assert second.content == _REAL_RESULT

    async def test_unlisted_tool_is_never_deduped(self) -> None:
        middleware = DedupToolCallsMiddleware(tool_names=["grep"])
        request = _request("task", {"prompt": "investigate"})

        first = await middleware.awrap_tool_call(request, _echo_handler)
        second = await middleware.awrap_tool_call(request, _echo_handler)

        assert isinstance(first, ToolMessage)
        assert isinstance(second, ToolMessage)
        assert first.content == _REAL_RESULT
        assert second.content == _REAL_RESULT

    async def test_error_string_result_is_not_remembered_as_seen(self) -> None:
        """Tools swallow exceptions into "Error: ..." strings; a transient
        failure must not become the cached answer for those arguments."""
        middleware = DedupToolCallsMiddleware(tool_names=["verify_references"])
        request = _request("verify_references", {"references": ["a"]})

        async def transient_error_handler(req: ToolCallRequest) -> ToolMessage:
            return ToolMessage(
                content="Error: failed to verify references: connect refused",
                tool_call_id=req.tool_call["id"] or "",
                name=req.tool_call["name"],
            )

        first = await middleware.awrap_tool_call(request, transient_error_handler)
        retried = await middleware.awrap_tool_call(request, _echo_handler)

        assert isinstance(first, ToolMessage)
        assert str(first.content).startswith("Error:")
        assert isinstance(retried, ToolMessage)
        assert retried.content == _REAL_RESULT

    async def test_error_status_result_is_not_remembered_as_seen(self) -> None:
        """An uncaught tool exception surfaces as a ToolMessage with
        status="error" (ToolNode's default handling); same rule applies."""
        middleware = DedupToolCallsMiddleware(tool_names=["grep"])
        request = _request("grep", {"pattern": "alpha"})

        async def error_status_handler(req: ToolCallRequest) -> ToolMessage:
            return ToolMessage(
                content="LookupError: thesis not found",
                tool_call_id=req.tool_call["id"] or "",
                name=req.tool_call["name"],
                status="error",
            )

        await middleware.awrap_tool_call(request, error_status_handler)
        retried = await middleware.awrap_tool_call(request, _echo_handler)

        assert isinstance(retried, ToolMessage)
        assert retried.content == _REAL_RESULT

    async def test_block_content_result_is_deduped(self) -> None:
        """Success results with content-block lists (e.g. screenshots) are
        cached like plain strings."""
        middleware = DedupToolCallsMiddleware(tool_names=["screenshot_page"])
        request = _request("screenshot_page", {"page": 3})

        async def block_handler(req: ToolCallRequest) -> ToolMessage:
            return ToolMessage(
                content=[
                    {"type": "text", "text": "Screenshot of page 3:"},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
                ],
                tool_call_id=req.tool_call["id"] or "",
                name=req.tool_call["name"],
            )

        await middleware.awrap_tool_call(request, block_handler)
        second = await middleware.awrap_tool_call(request, block_handler)

        assert isinstance(second, ToolMessage)
        assert "Duplicate tool call" in str(second.content)

    async def test_clear_allows_reexecution(self) -> None:
        """After summarization removes earlier results, clear() must reopen
        previously seen calls."""
        middleware = DedupToolCallsMiddleware(tool_names=["grep"])
        request = _request("grep", {"pattern": "alpha"})

        await middleware.awrap_tool_call(request, _echo_handler)
        middleware.clear()
        after_clear = await middleware.awrap_tool_call(request, _echo_handler)

        assert isinstance(after_clear, ToolMessage)
        assert after_clear.content == _REAL_RESULT

    async def test_failed_call_is_not_remembered_as_seen(self) -> None:
        middleware = DedupToolCallsMiddleware(tool_names=["grep"])
        request = _request("grep", {"pattern": "alpha"})

        async def failing_handler(_: ToolCallRequest) -> ToolMessage:
            msg = "boom"
            raise RuntimeError(msg)

        with pytest.raises(RuntimeError):
            await middleware.awrap_tool_call(request, failing_handler)

        retried = await middleware.awrap_tool_call(request, _echo_handler)

        assert isinstance(retried, ToolMessage)
        assert retried.content == _REAL_RESULT

    def test_sync_path_dedups_identically(self) -> None:
        middleware = DedupToolCallsMiddleware(tool_names=["grep"])
        request = _request("grep", {"pattern": "alpha"})

        def handler(req: ToolCallRequest) -> ToolMessage:
            return ToolMessage(
                content=_REAL_RESULT,
                tool_call_id=req.tool_call["id"] or "",
                name=req.tool_call["name"],
            )

        first = middleware.wrap_tool_call(request, handler)
        second = middleware.wrap_tool_call(request, handler)

        assert isinstance(first, ToolMessage)
        assert first.content == _REAL_RESULT
        assert isinstance(second, ToolMessage)
        assert "Duplicate tool call" in str(second.content)

"""Middleware that short-circuits repeated identical read-only tool calls.

Agents sometimes re-issue a tool call with exactly the same arguments — in
parallel within one turn, or again later in the run. For read-only tools the
result cannot change, so the repeat only re-injects the same output into the
context. Return a short pointer message instead of re-executing.

Only attach this to an agent whose conversation persists across the calls
being deduplicated (e.g. the lead reviewer). Subagents spawned per dispatch
start fresh and have never seen the earlier result, so a pointer message
would dangle. Summarization breaks the same assumption mid-run — once older
tool results are replaced by a summary, the pointer has nothing to point at —
so the owner must call `clear()` whenever a summary replaces messages.

Error results are not deduplicated: the project's tools swallow exceptions
and return "Error: ..." strings, so without inspecting the result a transient
failure (service still starting, file briefly locked) would be cached as the
permanent answer for those arguments.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import ToolMessage

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Collection

    from langchain.agents.middleware.types import ToolCallRequest
    from langgraph.types import Command

_DUPLICATE_TEMPLATE = (
    "Duplicate tool call: this exact {name} call (same arguments) already "
    "returned its result earlier in this run. Reuse that result. If you need "
    "different data, change the arguments."
)

# All project tools render failures as strings with this prefix.
_ERROR_PREFIX = "Error:"


def _is_error_result(result: ToolMessage | Command[Any]) -> bool:
    if not isinstance(result, ToolMessage):
        return False
    if result.status == "error":
        return True
    content = result.content
    return isinstance(content, str) and content.startswith(_ERROR_PREFIX)


class DedupToolCallsMiddleware(AgentMiddleware):
    """Deduplicate identical calls to the given read-only tools within one run.

    List only deterministic, side-effect-free tools; stateful tools (e.g.
    `task`, `write_todos`) must not be included.
    """

    def __init__(self, tool_names: Collection[str]) -> None:
        super().__init__()
        self._tool_names = frozenset(tool_names)
        self._seen: set[str] = set()

    def clear(self) -> None:
        """Forget all seen calls.

        Call this when earlier tool results leave the conversation (e.g.
        summarization replaced them): the pointer message would otherwise
        reference a result the agent can no longer see.
        """
        self._seen.clear()

    def _duplicate_key(self, request: ToolCallRequest) -> str | None:
        name = request.tool_call.get("name", "")
        if name not in self._tool_names:
            return None
        return json.dumps(
            {"name": name, "args": request.tool_call.get("args", {})},
            sort_keys=True,
            ensure_ascii=False,
            default=str,
        )

    def _duplicate_message(self, request: ToolCallRequest) -> ToolMessage:
        name = request.tool_call["name"]
        return ToolMessage(
            content=_DUPLICATE_TEMPLATE.format(name=name),
            tool_call_id=request.tool_call["id"],
            name=name,
        )

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command[Any]],
    ) -> ToolMessage | Command[Any]:
        key = self._duplicate_key(request)
        if key is None:
            return handler(request)
        if key in self._seen:
            return self._duplicate_message(request)

        # Mark before executing so parallel duplicates within the same turn
        # are short-circuited too (the check-and-add is not interleaved).
        self._seen.add(key)
        try:
            result = handler(request)
        except Exception:
            self._seen.discard(key)
            raise
        if _is_error_result(result):
            self._seen.discard(key)
        return result

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command[Any]]],
    ) -> ToolMessage | Command[Any]:
        key = self._duplicate_key(request)
        if key is None:
            return await handler(request)
        if key in self._seen:
            return self._duplicate_message(request)

        self._seen.add(key)
        try:
            result = await handler(request)
        except Exception:
            self._seen.discard(key)
            raise
        if _is_error_result(result):
            self._seen.discard(key)
        return result

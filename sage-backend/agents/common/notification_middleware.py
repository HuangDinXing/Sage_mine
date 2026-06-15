from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from langchain.agents.middleware import AgentMiddleware, AgentState
from langchain_core.messages import ToolMessage
from langchain_core.output_parsers import StrOutputParser
from langgraph.prebuilt.tool_node import ToolCallRequest
from langgraph.types import Command

from agents.common.context import AgentContext
from agents.common.notification import Notification


class NotificationMiddleware(AgentMiddleware[AgentState, AgentContext]):
    """Forwards user-facing tool results to the client's event stream.

    LLM token streaming is handled by Agent via astream(stream_mode="messages");
    this middleware only covers tool outputs, which don't stream token-by-token.

    Only tools in _USER_FACING_TOOLS are forwarded. The deep agent's built-in
    scaffolding tools (write_todos, ls, read_file, ...) produce internal bookkeeping
    output (e.g. an empty file list "[]") that should not leak into the chat.
    """

    # Tools whose results are meant for the end user.
    _USER_FACING_TOOLS = frozenset({"review_tool"})

    def __init__(self, notification: Notification, client_id: UUID) -> None:
        super().__init__()
        self._notification = notification
        self._client_id = client_id

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command[Any]]],
    ) -> ToolMessage | Command[Any]:
        # Execute the tool first
        result: ToolMessage | Command[Any] = await handler(request)

        if not isinstance(result, ToolMessage):
            return result

        if request.tool_call["name"] not in self._USER_FACING_TOOLS:
            return result

        parser = StrOutputParser()

        await self._notification.send_message(
            self._client_id,
            await parser.ainvoke(result),
        )

        return result

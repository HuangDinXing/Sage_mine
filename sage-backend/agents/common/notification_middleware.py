from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import ToolMessage
from langchain_core.output_parsers import StrOutputParser
from langgraph.prebuilt.tool_node import ToolCallRequest
from langgraph.types import Command

from agents.common.notification import Notification


class NotificationMiddleware(AgentMiddleware):
    """Forwards tool results to the client's event stream.

    LLM token streaming is handled by Agent via astream(stream_mode="messages");
    this middleware only covers tool outputs, which don't stream token-by-token.
    """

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

        parser = StrOutputParser()

        await self._notification.send_message(
            self._client_id,
            await parser.ainvoke(result),
        )

        return result

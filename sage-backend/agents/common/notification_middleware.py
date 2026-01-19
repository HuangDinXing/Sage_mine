from collections.abc import Awaitable, Callable
from typing import Any

from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
)
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.output_parsers import StrOutputParser
from langgraph.prebuilt.tool_node import ToolCallRequest
from langgraph.runtime import Runtime
from langgraph.types import Command

from agents.common.context import AgentContext
from agents.common.notification import Notification


class NotificationMiddleware(AgentMiddleware):
    def __init__(self, notification: Notification) -> None:
        super().__init__()
        self._notification = notification

    async def aafter_model(
        self,
        state: AgentState[Any],
        runtime: Runtime[AgentContext],
    ) -> dict[str, Any] | None:
        context = runtime.context
        if context is None or not context.client_id:
            return None

        messages = state.get("messages", [])
        if not messages:
            return None

        latest_message = messages[-1]

        if not isinstance(latest_message, AIMessage):
            return None

        parser = StrOutputParser()

        await self._notification.send_message(
            context.client_id,
            await parser.ainvoke(latest_message),
        )

        return None

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command]],
    ) -> ToolMessage | Command:
        # Execute the tool first
        result: ToolMessage | Command[Any] = await handler(request)

        context = request.runtime.context
        if context is None or not context.client_id:
            return result

        if not isinstance(result, ToolMessage):
            return result

        parser = StrOutputParser()

        await self._notification.send_message(
            context.client_id,
            await parser.ainvoke(result),
        )

        return result

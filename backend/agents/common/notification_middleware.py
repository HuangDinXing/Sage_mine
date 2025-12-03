from typing import Any

from langchain.agents.middleware import after_model, wrap_tool_call
from langchain.agents.middleware.types import AgentState
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.runtime import Runtime
from langgraph.types import Command

from agents.common.context import AgentContext


@after_model
async def notification_after_model_middleware(
    state: AgentState,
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

    if isinstance(latest_message.content, str):
        await context.notification.send_message(
            context.client_id,
            str(latest_message.content),
        )
    else:
        for chunk in latest_message.content:
            if chunk["type"] == "text":
                await context.notification.send_message(
                    context.client_id,
                    str(chunk["text"]),
                )

    return None


@wrap_tool_call
async def notification_wrap_tool_call_middleware(
    request,
    handler,
) -> ToolMessage | Command:
    # Execute the tool first
    result = await handler(request)

    context = request.runtime.context
    if context is None or not context.client_id:
        return None

    if not isinstance(result, ToolMessage):
        return None

    if isinstance(result.content, str):
        await context.notification.send_message(
            context.client_id,
            str(result.content),
        )
    else:
        for chunk in result.content:
            if chunk["type"] == "text":
                await context.notification.send_message(
                    context.client_id,
                    str(chunk["text"]),
                )

    return result

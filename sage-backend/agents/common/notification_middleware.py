from typing import Any
from uuid import UUID

from langchain.agents.middleware import after_model, wrap_tool_call
from langchain.agents.middleware.types import AgentState
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.output_parsers import StrOutputParser
from langgraph.runtime import Runtime
from langgraph.types import Command

from agents.common.context import AgentContext


@after_model
async def notification_after_model_middleware(
    state: AgentState[Any],
    runtime: Runtime[AgentContext],
) -> dict[str, Any] | None:
    context = runtime.context
    if context is None or not context.client_id or context.notification is None:
        return None

    messages = state.get("messages", [])
    if not messages:
        return None

    latest_message = messages[-1]

    if not isinstance(latest_message, AIMessage):
        return None

    parser = StrOutputParser()

    # Ensure client_id is a UUID
    client_id = (
        context.client_id
        if isinstance(context.client_id, UUID)
        else UUID(context.client_id)
    )

    await context.notification.send_message(
        client_id,
        await parser.ainvoke(latest_message),
    )

    return None


@wrap_tool_call  # type: ignore[call-overload]
async def notification_wrap_tool_call_middleware(
    request: Any,
    handler: Any,
) -> ToolMessage | Command[Any]:
    # Execute the tool first
    result: ToolMessage | Command[Any] = await handler(request)

    context = request.runtime.context
    if context is None or not context.client_id or context.notification is None:
        return result

    if not isinstance(result, ToolMessage):
        return result

    parser = StrOutputParser()

    # Ensure client_id is a UUID
    client_id = (
        context.client_id
        if isinstance(context.client_id, UUID)
        else UUID(context.client_id)
    )

    await context.notification.send_message(
        client_id,
        await parser.ainvoke(result),
    )

    return result

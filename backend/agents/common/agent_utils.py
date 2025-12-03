from uuid import UUID

from langchain_core.messages import AIMessage, AnyMessage
from langchain_core.runnables.config import RunnableConfig


def build_workflow_config(conversation_id: UUID) -> RunnableConfig:
    return {
        "configurable": {"thread_id": str(conversation_id)},
    }


def is_tool_call_message(message: AnyMessage) -> bool:
    return isinstance(message, AIMessage) and bool(message.tool_calls)

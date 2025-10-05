"""Common utility functions for agent operations.

This module provides reusable utility functions for LangGraph agents,
including configuration builders and other commonly used operations.
"""

from uuid import UUID

from langchain_core.messages import AIMessage, AnyMessage
from langchain_core.runnables.config import RunnableConfig


def build_workflow_config(conversation_id: UUID) -> RunnableConfig:
    """Build a RunnableConfig for LangGraph workflow execution.

    Creates a configuration dictionary with the conversation ID as the thread identifier,
    which is used by LangGraph's checkpointer to maintain conversation state.

    Args:
        conversation_id: Unique identifier for the conversation thread.

    Returns:
        RunnableConfig dictionary containing the thread configuration.

    Example:
        >>> from uuid import uuid4
        >>> conversation_id = uuid4()
        >>> config = build_workflow_config(conversation_id)
        >>> # Use with LangGraph workflow
        >>> await workflow.ainvoke(state, config=config)
    """
    return {
        "configurable": {"thread_id": str(conversation_id)},
    }


def is_tool_call_message(message: AnyMessage) -> bool:
    """Check if a message is a tool call.

    Args:
        message (AnyMessage): The message to check.

    Returns:
        bool: True if the message is a tool call, False otherwise.
    """
    return isinstance(message, AIMessage) and bool(message.tool_calls)

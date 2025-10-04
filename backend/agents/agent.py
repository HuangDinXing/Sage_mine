#!/usr/bin/env python3

import asyncio
from typing import TYPE_CHECKING
from uuid import UUID

from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    SystemMessage,
)
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langsmith import traceable
from psycopg_pool import AsyncConnectionPool

from agents.common.models import AgentModel
from agents.common.notification import Notification
from db_config import CONNECT_ARGS, DATABASE_DSN
from models import Thesis as PydanticThesis
from models.base import ChatbotState
from models.base import Message as PydanticMessage
from utils import logger
from utils.config import Config

if TYPE_CHECKING:
    from langchain_core.runnables.config import RunnableConfig

SYSTEM_PROMPT = """<role>你是一位專門協助學術論文寫作的AI Agent，幫助使用者撰寫論文、解答論文相關問題，並提供專業建議。</role>

<instructions>
1. 請勿向使用者要求提供論文內容，請使用工具取得所需資訊。
2. 如果是從工具取得的資訊，請直接引用，維持縮排等完整內容，不要進行改寫。
3. 請在最後的回答中進行總結，並且詢問使用者需要什麼其他協助。
</instructions>
"""


class Chatbot:
    """AI-powered academic thesis writing advisor chatbot.

    This class implements a sophisticated chatbot that assists with academic thesis
    writing consultation. It uses LangGraph workflows to orchestrate between
    different tools (self-RAG for content queries and optimization for thesis improvement)
    and maintains persistent conversation memory using PostgreSQL checkpoints.

    The chatbot follows a decision-making process to determine the most appropriate
    response strategy based on user intent:
    - Content queries/analysis: Uses self_rag tool
    - Comprehensive optimization: Uses optimize_thesis_tool
    - General knowledge: Direct response

    Attributes:
        __tools (List): Available tools for the chatbot (self_rag, optimize_thesis).
        __notification (Notification): Service for sending messages to clients.
        __llm_with_tools: LLM instance bound with available tools.
        __checkpointer (AsyncPostgresSaver): PostgreSQL-based conversation memory.
        __workflow: Compiled LangGraph workflow for conversation orchestration.
        __pool (ConnectionPool): Database connection pool for checkpoints.
    """

    def __init__(
        self,
        notification: Notification,
        config: Config,
        model: AgentModel,
    ) -> None:
        """Initialize the Chatbot with tools, LLM, and workflow.

        Sets up the complete chatbot system including tools, language model,
        conversation memory, and workflow orchestration.

        Args:
            notification (Notification): Service for sending notifications to clients.

        Raises:
            Exception: If initialization of any component fails.
        """
        super().__init__()
        self.__notification = notification
        self.config = config
        self.__is_initialized = asyncio.Event()
        self.model = model

        asyncio.create_task(self.__setup())

    async def __setup(self) -> None:
        logger.info(
            "Initializing Chatbot with LLM model: %s",
            self.config.large_llm_model,
        )

        try:
            # Import tools dynamically to avoid circular imports
            from agents.diagram.tool import generate_diagram_tool
            from agents.diff_to_operation import diff_to_operation_tool
            from agents.image_reader.tool import read_image_tool
            from agents.mistakes_analysis import mistakes_analysis_tool
            from agents.paragraph_checker import check_paragraph_tool
            from agents.retrieval import thesis_retrieval_tool
            from agents.self_rag.tool import self_rag_tool

            self.__tools = [
                self_rag_tool,
                mistakes_analysis_tool,
                generate_diagram_tool,
                diff_to_operation_tool,
                thesis_retrieval_tool,
                read_image_tool,
                check_paragraph_tool,
            ]

            logger.debug(
                "Loading chatbot tools: %s",
                [tool.name for tool in self.__tools],
            )

            self.__llm_with_tools = self.model.bind_tools(self.__tools)
            logger.debug("LLM with tools initialized successfully")

            # Initialize checkpointer for conversation memory
            self.__checkpointer = await self.__create_checkpointer()
            logger.debug("PostgreSQL checkpointer initialized successfully")

            # Create and compile workflow
            self.__workflow = self.__create_workflow()
            logger.info("Chatbot workflow compiled successfully")

            logger.info("Chatbot initialization completed successfully")

            self.__is_initialized.set()
        except Exception as e:
            logger.error("Failed to initialize Chatbot: %s", str(e), exc_info=True)
            raise

    async def __create_checkpointer(self):
        """Create PostgreSQL-based conversation memory checkpointer.

        Sets up persistent conversation storage using PostgreSQL to maintain
        conversation context across sessions.

        Returns:
            AsyncPostgresSaver: Configured checkpointer for conversation persistence.

        Raises:
            Exception: If database connection or checkpointer setup fails.
        """
        try:
            logger.debug("Creating PostgreSQL connection pool for checkpointer")

            self.__pool = AsyncConnectionPool(
                conninfo=DATABASE_DSN,
                max_size=20,
                kwargs=CONNECT_ARGS,
            )

            await self.__pool.open(wait=True)

            logger.debug("Connection pool created with max_size=20")

            checkpointer = AsyncPostgresSaver(self.__pool)
            await checkpointer.setup()

            logger.debug("PostgreSQL checkpointer setup completed")

            return checkpointer
        except Exception as e:
            logger.error(
                "Failed to create checkpointer: %s",
                str(e),
                exc_info=True,
            )
            raise

    def __create_workflow(self):
        """Create the LangGraph conversation workflow.

        Sets up the workflow graph that orchestrates the conversation flow
        between the main chatbot node and tool execution nodes.

        Returns:
            CompiledStateGraph: Compiled workflow ready for execution.

        Raises:
            Exception: If workflow creation or compilation fails.
        """
        try:
            logger.debug("Creating LangGraph workflow")

            workflow_builder = StateGraph(ChatbotState)

            # Add workflow nodes
            workflow_builder.add_node("chatbot", self.__chatbot_node)
            workflow_builder.add_node("tools", ToolNode(self.__tools))

            # Define workflow edges and conditional routing
            workflow_builder.add_edge(START, "chatbot")
            workflow_builder.add_conditional_edges(
                "chatbot",
                self.__check_tool_usage,
                {
                    "tools": "tools",
                    END: END,
                },
            )
            workflow_builder.add_edge("tools", "chatbot")

            compiled_workflow = workflow_builder.compile(
                checkpointer=self.__checkpointer,
            )

            logger.debug("LangGraph workflow compiled successfully")

            return compiled_workflow

        except Exception as e:
            logger.error("Failed to create workflow: %s", str(e), exc_info=True)
            raise

    @traceable
    async def __chatbot_node(self, state: ChatbotState):
        messages = state.get("messages")
        client_id = state.get("client_id")

        response = await self.__llm_with_tools.ainvoke(messages)

        await self.__notification.send_message(client_id, str(response.content))

        return {"messages": [*messages, response]}

    def __is_tool_call(self, message: AnyMessage) -> bool:
        return isinstance(message, AIMessage) and message.tool_calls

    def __check_tool_usage(self, state: ChatbotState):
        """Determine whether to continue to tools or end the workflow.

        Analyzes the last message in the state to decide if tool execution
        is needed or if the conversation should end.

        Args:
            state (ChatbotState): Current conversation state.

        Returns:
            str: "tools" to continue to tool execution, END to finish workflow.
        """
        messages = state["messages"]
        last_message = messages[-1] if messages else None

        if not last_message:
            logger.warning("No messages found in state, ending workflow")
            return END

        # Check if the last message has tool calls
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            tool_names = [
                tool_call.get("name", "unknown")
                for tool_call in last_message.tool_calls
            ]
            logger.debug("Routing to tools node for: %s", tool_names)
            return "tools"
        logger.debug("No tool calls found, ending workflow")
        return END

    async def chat(
        self,
        message: str,
        client_id: str,
        conversation_id: UUID,
        thesis: PydanticThesis | None = None,
    ) -> None:
        await self.__is_initialized.wait()

        logger.info(
            "Starting chat processing - Client: %s, Conversation: %s, Message length: %d",
            client_id,
            str(conversation_id),
            len(message) if message else 0,
        )

        try:
            # Validate input parameters
            if not message or not isinstance(message, str):
                msg = f"Invalid message format: {type(message).__name__}"
                raise ValueError(msg)

            if not client_id or not isinstance(client_id, str):
                msg = f"Invalid client_id format: {type(client_id).__name__}"
                raise ValueError(
                    msg,
                )

            # Set up workflow configuration
            config: RunnableConfig = {
                "configurable": {"thread_id": str(conversation_id)},
            }

            # Get checkpoint tuple from storage
            checkpoint_tuple = await self.__checkpointer.aget_tuple(config)

            messages = []

            if checkpoint_tuple:
                current_checkpoint = checkpoint_tuple.checkpoint
                channel_data = current_checkpoint.get("channel_values", {})
                history_messages: list[AnyMessage] = channel_data.get("messages", [])
                messages = [*history_messages, HumanMessage(content=message)]
            else:
                messages = [
                    SystemMessage(content=SYSTEM_PROMPT),
                    HumanMessage(content=message),
                ]

            initial_state: ChatbotState = {
                "messages": messages,
                "thesis": thesis,
                "client_id": client_id,
            }

            await self.__workflow.ainvoke(initial_state, config=config)
        except Exception as e:
            error_context = f"Client: {client_id}, Conversation: {conversation_id}"
            detailed_error = f"Chat processing failed - {error_context}: {e!s}"

            logger.error(
                "Chat processing error - %s: %s",
                error_context,
                str(e),
                exc_info=True,
            )

            # Notify client of error
            try:
                await self.__notification.send_error(client_id, detailed_error)
            except Exception as notification_error:
                logger.exception(
                    "Failed to send error notification to client %s: %s",
                    client_id,
                    str(notification_error),
                )

            # Re-raise the original exception
            raise

    async def get_conversation_history(
        self,
        conversation_id: UUID,
    ) -> list[PydanticMessage]:
        """Retrieve conversation history from persistent storage.

        Fetches the complete conversation history for a given conversation ID
        from the PostgreSQL checkpointer, filtering out tool messages and
        system messages to return only human-AI exchanges.

        Args:
            conversation_id (UUID): Unique identifier for the conversation.

        Returns:
            List[PydanticMessage]: List of conversation messages (human and AI only).
        """

        await self.__is_initialized.wait()

        logger.info(
            "Retrieving conversation history for conversation: %s",
            str(conversation_id),
        )

        messages: list[PydanticMessage] = []

        try:
            config: RunnableConfig = {
                "configurable": {"thread_id": str(conversation_id)},
            }

            # Get checkpoint tuple from storage
            checkpoint_tuple = await self.__checkpointer.aget_tuple(config)

            if checkpoint_tuple:
                current_checkpoint = checkpoint_tuple.checkpoint
                channel_data = current_checkpoint.get("channel_values", {})
                history_messages: list[AnyMessage] = channel_data.get("messages", [])

                # Filter messages to include only human and AI exchanges
                filtered_messages = [
                    msg
                    for msg in history_messages
                    if isinstance(msg, HumanMessage | AIMessage)
                    and not self.__is_tool_call(msg)
                ]

                # Convert to Pydantic messages
                messages = [
                    PydanticMessage(
                        type=msg.type,
                        content=self.__format_message_content(msg.content),
                    )
                    for msg in filtered_messages
                ]

                logger.info(
                    "Retrieved %d messages for conversation: %s",
                    len(messages),
                    str(conversation_id),
                )

            else:
                logger.info(
                    "No checkpoint found for conversation: %s",
                    str(conversation_id),
                )

        except Exception as e:
            logger.error(
                "Failed to retrieve conversation history for %s: %s",
                str(conversation_id),
                str(e),
                exc_info=True,
            )
            # Return empty list instead of raising to maintain API stability

        return messages

    def __format_message_content(self, content: str | list[str | dict]) -> str:
        if isinstance(content, list):
            return "\n".join([self.__format_message_content(item) for item in content])
        if isinstance(content, dict):
            return "\n".join([f"{key}: {value}" for key, value in content.items()])

        return str(content)

    async def clear_conversation_history(self, conversation_id: UUID) -> bool:
        """Clear conversation history from persistent storage.

        Removes all stored conversation data for the specified conversation ID
        from the PostgreSQL checkpointer.

        Args:
            conversation_id (UUID): Unique identifier for the conversation to clear.

        Returns:
            bool: True if clearing was successful, False otherwise.
        """

        await self.__is_initialized.wait()

        logger.info(
            "Clearing conversation history for conversation: %s",
            str(conversation_id),
        )

        try:
            await self.__checkpointer.adelete_thread(str(conversation_id))

            logger.info(
                "Successfully cleared conversation history for: %s",
                str(conversation_id),
            )
            return True

        except Exception as e:
            logger.error(
                "Failed to clear conversation history for %s: %s",
                str(conversation_id),
                str(e),
                exc_info=True,
            )
            return False

    async def close_pool(self) -> None:
        """Close the database connection pool.

        Properly closes the PostgreSQL connection pool used by the checkpointer
        to ensure clean resource cleanup.
        """
        if hasattr(self, "_Chatbot__pool") and self.__pool:
            try:
                await self.__pool.close()
                logger.info(
                    "Chatbot PostgreSQL connection pool closed successfully",
                )
            except Exception as e:
                logger.error(
                    "Error closing Chatbot PostgreSQL connection pool: %s",
                    str(e),
                    exc_info=True,
                )
        else:
            logger.debug("No connection pool to close or pool already closed")

    def __del__(self) -> None:
        """Cleanup resources on object destruction.

        Ensures that database connections are properly closed when the
        Chatbot object is garbage collected, preventing connection leaks.
        """
        if hasattr(self, "_Chatbot__pool") and self.__pool and not self.__pool.closed:
            self.close_pool()
            logger.warning(
                "Chatbot PostgreSQL connection pool was not properly closed before object destruction. "
                "Consider calling close_pool() explicitly.",
            )

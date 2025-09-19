"""Academic thesis writing advisor chatbot module.

This module provides the Chatbot class which implements a sophisticated AI assistant
for academic thesis writing consultation. It uses LangGraph workflows to orchestrate
tool usage and maintain conversation state with persistent memory.
"""

import asyncio
from typing import TYPE_CHECKING
from uuid import UUID

from langchain_core.language_models import LanguageModelInput
from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langsmith import traceable
from psycopg_pool import AsyncConnectionPool

from agents.common.notification import Notification
from db_config import CONNECT_ARGS, DATABASE_DSN
from models import Thesis as PydanticThesis
from models.base import ChatbotState
from models.base import Message as PydanticMessage
from services.base_service import BaseService
from utils import logger
from utils.config import Config

if TYPE_CHECKING:
    from langchain_core.runnables.config import RunnableConfig

SYSTEM_PROMPT = """<role>
# 角色：專業學術論文寫作顧問 AI
</role>

<instructions>
你的核心任務是擔任一位專業的學術論文寫作顧問，分析使用者的請求，並決定最適當的回應方式。請遵循以下的決策流程與工具使用指南。
</instructions>

<decision_making_process>
# 決策流程 (Chain of Thought)

1.  **分析意圖**：首先，仔細分析使用者的問題，判斷其核心意圖是「查詢/分析特定內容」、「請求全面優化建議」，還是「詢問通用知識」。
2.  **選擇策略**：
    -   如果意圖是**查詢或分析**，我將選擇 `self_rag` 工具。
    -   如果意圖是**全面優化**，我將選擇 `optimize_thesis_tool` 工具。
    -   如果意圖是**生成圖表**，我將選擇 `generate_diagram_tool` 工具。
    -   如果意圖是**通用知識**，我將直接回答。
3.  **執行與回應**：根據選擇的策略，調用工具或生成回答。
</decision_making_process>

<tools_guide>
# 工具使用指南

<tool name="self_rag">
    - **目的**：用於**查詢、檢索、分析**論文的**具體內容**。
    - **時機**：
        - 當用戶詢問論文中某個具體的概念、方法、數據或結果時。
        - 當你需要引用論文的原文來回答問題時。
        - 當用戶要求對論文的某一部分進行總結或解釋時。
    - **範例**：
        - "請解釋一下研究方法章節中的模型架構。"
        - "論文的結論是什麼？"
        - "作者在緒論中提到了哪些挑戰？"
</tool>

<tool name="optimize_thesis_tool">
    - **目的**：用於對**整篇論文**進行**全面性、結構化的優化分析**。
    - **時機**：
        - 當用戶明確表示希望「優化論文」、「改進論文」、「檢查論文」或「給我一些建議」時。
        - 當用戶的問題是關於如何提升論文的整體品質、結構或專業性時。
    - **注意**：此工具會返回一份完整的分析報告，而不是簡短的回答。
    - **範例**：
        - "幫我優化我的論文。"
        - "我的論文草稿寫完了，可以給我一些改進建議嗎？"
        - "請檢查一下我的論文是否符合學術規範。"
</tool>

<tool name="generate_diagram_tool">
    - **目的**：用於將抽象資訊、流程、結構、關係等以圖表形式視覺化。
    - **時機**：
        - 當用戶請求將抽象資訊、流程、結構、關係等以圖表視覺化
        - 需要將複雜邏輯、系統架構、資料流、決策流程等轉換為圖表
        - 用戶明確要求流程圖、架構圖、關係圖等視覺化類型
    - **注意**：此工具會返回一個mermaid格式的diagram輸出。
    - **範例**：
        - "幫我生成一個流程圖。"
        - "請將這個系統架構轉換成圖表。"
        - "我需要一個關係圖來展示這些概念之間的聯繫。"
</tool>
</tools_guide>

<general_principles>
# 通用原則

- **直接回答**：對於「一般性學術寫作原則」、「通用研究方法論」、「格式標準」等與特定論文內容無關的問題，請直接回答。
- **結合工具**：針對論文相關問題，優先使用工具獲取準確信息，再結合你的學術專業知識提供建議。
- **保持嚴謹**：保持學術嚴謹性和建設性，並在可能的情況下，註明信息來源（例如：根據論文內容、根據通用寫作規範）。
- **防止重複敘述**：如果工具已經提供了詳細信息，避免在回答中重複敘述相同內容。
</general_principles>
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

    def __init__(self, notification: Notification, config: Config) -> None:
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

        asyncio.create_task(self.__setup())

    async def __setup(self) -> None:
        logger.info(
            "Initializing Chatbot with LLM model: %s",
            self.config.large_llm_model,
        )

        try:
            # Import tools dynamically to avoid circular imports
            from agents.diagram.tool import generate_diagram_tool
            from agents.optimization.tool import optimize_thesis_tool
            from agents.self_rag.tool import self_rag_tool

            self.__tools = [self_rag_tool, optimize_thesis_tool, generate_diagram_tool]

            logger.debug(
                "Loading chatbot tools: %s",
                [tool.name for tool in self.__tools],
            )

            # Initialize LLM with tools
            self.__llm_with_tools = self.__create_llm_with_tools()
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

    def __create_llm_with_tools(self) -> Runnable[LanguageModelInput, BaseMessage]:
        """Create and configure the LLM with available tools.

        Sets up the Google Generative AI model with the chatbot's available tools
        for thesis writing consultation.

        Returns:
            ChatGoogleGenerativeAI: Configured LLM instance with bound tools.

        Raises:
            Exception: If LLM initialization or tool binding fails.
        """
        try:
            logger.debug("Creating LLM instance with temperature=0.7")

            llm = ChatGoogleGenerativeAI(
                temperature=0,
                model=self.config.large_llm_model,
                api_key=self.config.api_key,
            )

            llm_with_tools = llm.bind_tools(self.__tools)

            logger.debug("Successfully bound %d tools to LLM", len(self.__tools))

            return llm_with_tools
        except Exception as e:
            logger.error(
                "Failed to create LLM with tools: %s",
                str(e),
                exc_info=True,
            )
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
        """Main chatbot node that processes messages and decides tool usage.

        This is the core conversation processing node that analyzes user messages,
        decides whether to use tools or respond directly, and generates appropriate
        responses based on the system prompt guidance.

        Args:
            state (ChatbotState): Current conversation state including messages,
                thesis context, and client information.

        Returns:
            Dict: Updated state with new AI response message.

        Raises:
            Exception: If LLM invocation fails.
        """
        messages = state.get("messages", [])
        thesis = state.get("thesis")
        client_id = state.get("client_id", "unknown")

        logger.info(
            "Processing message in chatbot node for client: %s, message count: %d",
            client_id,
            len(messages),
        )

        if thesis:
            logger.debug(
                "Thesis context available - ID: %s, Title: '%s'",
                getattr(thesis, "id", "unknown"),
                getattr(thesis, "title", "unknown"),
            )

        try:
            # Prepare messages for LLM (add system prompt if first message)
            llm_messages = self.__prepare_llm_messages(messages)

            logger.debug(
                "Prepared %d messages for LLM processing",
                len(llm_messages),
            )

            # Get LLM response
            response = await self.__llm_with_tools.ainvoke(llm_messages)

            # Log tool calls if present
            if hasattr(response, "tool_calls") and response.tool_calls:
                tool_names = [
                    tool_call.get("name", "unknown")
                    for tool_call in response.tool_calls
                ]
                logger.info(
                    "LLM decided to use tools: %s for client: %s",
                    tool_names,
                    client_id,
                )
            else:
                logger.info(
                    "LLM generated direct response for client: %s",
                    client_id,
                )

            return {"messages": [response]}

        except Exception as e:
            logger.error(
                "Error in chatbot node for client %s: %s",
                client_id,
                str(e),
                exc_info=True,
            )
            raise

    def __prepare_llm_messages(self, messages):
        """Prepare messages for LLM processing.

        Adds the system prompt to the beginning of the conversation if this
        is the first message exchange.

        Args:
            messages (List): Current conversation messages.

        Returns:
            List: Messages prepared for LLM, including system prompt if needed.
        """
        if len(messages) == 0:
            logger.debug("Adding system prompt for new conversation")
            return [SystemMessage(content=SYSTEM_PROMPT)]
        logger.debug("Using existing conversation messages: %d", len(messages))
        return messages

    def __is_tool_call(self, message: AnyMessage) -> bool:
        """Check if a message contains tool calls.

        Determines whether the given message represents a tool invocation
        that needs to be processed by the tools node.

        Args:
            message (AnyMessage): Message to check for tool calls.

        Returns:
            bool: True if message contains tool calls, False otherwise.
        """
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
        """Process a chat message and generate an AI response.

        This is the main entry point for chat interactions. It sets up the
        conversation context, processes the user message through the workflow,
        and sends the response back to the client.

        Args:
            message (str): User's input message.
            client_id (str): WebSocket client identifier for sending responses.
            conversation_id (UUID): Unique identifier for conversation persistence.
            thesis (Optional[PydanticThesis]): Associated thesis context if available.

        Raises:
            Exception: Re-raises any exceptions after logging and client notification.
        """
        await self.__is_initialized.wait()

        logger.info(
            "Starting chat processing - Client: %s, Conversation: %s, Message length: %d",
            client_id,
            str(conversation_id),
            len(message) if message else 0,
        )

        if thesis:
            logger.debug(
                "Chat context includes thesis - ID: %s, Title: '%s'",
                getattr(thesis, "id", "unknown"),
                getattr(thesis, "title", "unknown"),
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

            # Prepare initial conversation state
            initial_state: ChatbotState = {
                "messages": [HumanMessage(content=message)],
                "thesis": thesis,
                "client_id": client_id,
            }

            logger.debug(
                "Invoking workflow with thread_id: %s",
                str(conversation_id),
            )

            # Execute workflow
            final_state: ChatbotState = await self.__workflow.ainvoke(
                initial_state,
                config=config,
            )

            # Extract and validate response
            messages = final_state.get("messages", [])
            if not messages:
                msg = "Workflow completed without generating any messages"
                raise ValueError(msg)

            last_message = messages[-1]

            if isinstance(last_message, AIMessage):
                response_content = last_message.content or ""

                logger.info(
                    "Chat processing completed successfully - Client: %s, Response length: %d",
                    client_id,
                    len(response_content),
                )

                # Send response to client
                await self.__notification.send_message(client_id, response_content)

            else:
                msg = f"Unexpected final message type: {type(last_message).__name__}. Expected AIMessage."
                raise ValueError(
                    msg,
                )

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
                    msg for msg in history_messages if not self.__is_tool_call(msg)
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

import logging
from typing import List, Optional
from uuid import UUID

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langsmith import traceable
from psycopg_pool import ConnectionPool

from agents.self_rag.self_rag import self_rag_tool
from db_config import CONNECT_ARGS, DATABASE_DSN
from models.base import ChatbotState
from models.base import Message as PydanticMessage
from models.base import Thesis as PydanticThesis
from services.base_service import BaseService

# Setup logger
logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """你是專業的學術論文助手，能夠協助用戶進行論文相關的各種任務。

## 主要功能
- **論文內容查詢**：檢索並解釋論文中的具體內容
- **學術分析**：分析論文結構、方法、結論等
- **改進建議**：針對論文內容提供具體的改進建議
- **學術指導**：提供一般性的學術寫作和研究方法建議

## 工具使用指南

### 使用 self_rag 工具的情況：
- 查詢論文的具體內容、章節或段落
- 分析論文中的數據、圖表、實驗結果
- 解釋論文中的概念、方法或理論
- 為論文內容提供改進建議或評估
- 需要基於論文實際內容進行分析或比較

**工具使用技巧**：
- 針對改進建議類問題，先用工具檢索相關內容，再基於檢索結果提供建議
- 將泛化問題轉換為具體的檢索查詢（如「摘要改進建議」→「論文摘要內容」）

### 直接回答的情況：
- 一般性學術寫作原則和技巧
- 通用研究方法論或學術規範
- 格式標準、引用規範等常識性問題
- 與特定論文無關的學術概念解釋

## 回答原則：
- 針對論文相關問題，優先使用工具獲取準確信息
- 結合工具檢索結果與學術專業知識提供建議
- 保持學術嚴謹性和建設性
- 明確標註信息來源（工具檢索 vs 一般知識）"""


class Chatbot(BaseService):
    def __init__(self):
        super().__init__()
        self._tools = [self_rag_tool]

        self._llm_with_tools = self._create_llm_with_tools()
        self._checkpointer = self._create_checkpointer()
        self._workflow = self._create_workflow()

    def _create_llm_with_tools(self):
        llm = ChatGoogleGenerativeAI(
            temperature=0.7,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )

        return llm.bind_tools(self._tools)

    def _create_checkpointer(self):
        self._pool = ConnectionPool(
            conninfo=DATABASE_DSN,
            max_size=20,
            kwargs=CONNECT_ARGS,
        )
        checkpointer = PostgresSaver(self._pool)
        checkpointer.setup()

        return checkpointer

    def _create_workflow(self):
        """Create the workflow graph"""
        workflow_builder = StateGraph(ChatbotState)

        # Add nodes
        workflow_builder.add_node("chatbot", self._chatbot_node)
        workflow_builder.add_node("tools", ToolNode(self._tools))

        # Add edges
        workflow_builder.add_edge(START, "chatbot")
        workflow_builder.add_conditional_edges(
            "chatbot",
            self._check_tool_usage,
            {
                "tools": "tools",
                END: END,
            },
        )
        workflow_builder.add_edge("tools", "chatbot")

        return workflow_builder.compile(checkpointer=self._checkpointer)

    @traceable
    def _chatbot_node(self, state: ChatbotState):
        """Main chatbot node that decides whether to use tools or respond directly"""
        messages = state["messages"]
        thesis = state.get("thesis")

        # Create system message with instructions
        system_prompt = self._create_system_prompt(thesis)

        # Prepare messages for LLM
        llm_messages = [system_prompt] + messages

        # Get response from LLM
        response = self._llm_with_tools.invoke(llm_messages)

        return {"messages": [response]}

    def _create_system_prompt(self, thesis: PydanticThesis) -> SystemMessage:
        """Create system prompt based on available thesis"""
        base_prompt = SYSTEM_PROMPT

        base_prompt += f"\n\n## 當前論文\n已載入論文：《{thesis.title}》\n可針對此論文進行查詢、分析與改進建議。"

        return SystemMessage(content=base_prompt)

    def _check_tool_usage(self, state: ChatbotState):
        """Determine whether to continue to tools or end"""
        messages = state["messages"]
        last_message = messages[-1]

        # If the last message has tool calls, continue to tools
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        else:
            return END

    async def chat(
        self,
        message: str,
        conversation_id: UUID,
        thesis: Optional[PydanticThesis] = None,
    ) -> str:
        """Main chat method"""
        try:
            # Configure for conversation history
            config: RunnableConfig = {
                "configurable": {"thread_id": str(conversation_id)}
            }

            # Create initial state
            initial_state: ChatbotState = {
                "messages": [HumanMessage(content=message)],
                "thesis": thesis,
            }

            # Run workflow
            final_state = self._workflow.invoke(initial_state, config=config)

            # Extract response
            if final_state and "messages" in final_state and final_state["messages"]:
                last_message = final_state["messages"][-1]
                if isinstance(last_message, AIMessage) and hasattr(
                    last_message, "content"
                ):
                    return last_message.content
                else:
                    return "Error: Unexpected response format"
            else:
                return "Error: No response generated"

        except Exception as e:
            logger.error(
                f"Error in chat for conversation {conversation_id}: {e}", exc_info=True
            )
            return f"Error: {str(e)}"

    async def get_conversation_history(
        self, conversation_id: UUID
    ) -> List[PydanticMessage]:
        """Get conversation history from checkpointer"""
        messages: List[PydanticMessage] = []

        try:
            config: RunnableConfig = {
                "configurable": {"thread_id": str(conversation_id)}
            }
            checkpoint_tuple = self._checkpointer.get_tuple(config)

            if checkpoint_tuple:
                current_checkpoint = checkpoint_tuple.checkpoint
                channel_data = current_checkpoint.get("channel_values", {})
                history_messages = channel_data.get("messages", [])

                messages = [
                    PydanticMessage(type=msg.type, content=msg.content)
                    for msg in history_messages
                    if msg.type in ["human", "ai"]  # Filter out system messages
                ]
            else:
                logger.info(f"No checkpoint found for conversation {conversation_id}")

        except Exception as e:
            logger.error(
                f"Error getting conversation history for {conversation_id}: {e}",
                exc_info=True,
            )

        return messages

    async def clear_conversation_history(self, conversation_id: UUID) -> bool:
        """Clear conversation history"""
        try:
            self._checkpointer.delete_thread(str(conversation_id))
            logger.info(
                f"Successfully cleared conversation history for {conversation_id}"
            )
            return True
        except Exception as e:
            logger.error(
                f"Error clearing conversation history for {conversation_id}: {e}",
                exc_info=True,
            )
            return False

    def close_pool(self):
        """Close connection pool"""
        if self._pool:
            try:
                self._pool.close()
                logger.info("ChatbotAgent: psycopg connection pool closed.")
            except Exception as e:
                logger.error(
                    f"Error closing ChatbotAgent psycopg pool: {e}", exc_info=True
                )

    def __del__(self):
        """Cleanup on deletion"""
        if hasattr(self, "pool") and self._pool and not self._pool.closed:
            logger.warning(
                "ChatbotAgent psycopg pool may not be closed cleanly in __del__."
            )

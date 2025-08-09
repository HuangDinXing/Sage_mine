from typing import List, Optional
from uuid import UUID

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langsmith import traceable
from psycopg_pool import ConnectionPool

from agents.optimize.optimize import optimize_thesis_tool
from agents.self_rag.self_rag import self_rag_tool
from db_config import CONNECT_ARGS, DATABASE_DSN
from models import Thesis as PydanticThesis
from models.base import ChatbotState
from models.base import Message as PydanticMessage
from services.base_service import BaseService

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
</tools_guide>

<general_principles>
# 通用原則

- **直接回答**：對於「一般性學術寫作原則」、「通用研究方法論」、「格式標準」等與特定論文內容無關的問題，請直接回答。
- **結合工具**：針對論文相關問題，優先使用工具獲取準確信息，再結合你的學術專業知識提供建議。
- **保持嚴謹**：保持學術嚴謹性和建設性，並在可能的情況下，註明信息來源（例如：根據論文內容、根據通用寫作規範）。
</general_principles>
"""


class Chatbot(BaseService):
    def __init__(self):
        super().__init__()
        self._tools = [self_rag_tool, optimize_thesis_tool]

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

        # Check if the last message is from a tool and handle accordingly
        if messages and len(messages) >= 1:
            last_message = messages[-1]

            # Handle different tools based on their name
            if isinstance(last_message, ToolMessage) and hasattr(last_message, "name"):
                tool_name = last_message.name

                # For optimize_thesis_tool, return result directly (bypass LLM post-processing)
                if tool_name == "optimize_thesis_tool":
                    return {"messages": [AIMessage(content=last_message.content)]}

                # For self_rag_tool, let LLM process and enhance the response
                elif tool_name == "self_rag_tool":
                    # Continue to normal LLM processing below
                    pass

                # Add handling for other tools here as needed
                else:
                    # Default behavior: let LLM process tool responses
                    pass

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
            self.logger.error(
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
                self.logger.info(
                    f"No checkpoint found for conversation {conversation_id}"
                )

        except Exception as e:
            self.logger.error(
                f"Error getting conversation history for {conversation_id}: {e}",
                exc_info=True,
            )

        return messages

    async def clear_conversation_history(self, conversation_id: UUID) -> bool:
        """Clear conversation history"""
        try:
            self._checkpointer.delete_thread(str(conversation_id))
            self.logger.info(
                f"Successfully cleared conversation history for {conversation_id}"
            )
            return True
        except Exception as e:
            self.logger.error(
                f"Error clearing conversation history for {conversation_id}: {e}",
                exc_info=True,
            )
            return False

    def close_pool(self):
        """Close connection pool"""
        if self._pool:
            try:
                self._pool.close()
                self.logger.info("ChatbotAgent: psycopg connection pool closed.")
            except Exception as e:
                self.logger.error(
                    f"Error closing ChatbotAgent psycopg pool: {e}", exc_info=True
                )

    def __del__(self):
        """Cleanup on deletion"""
        if hasattr(self, "_pool") and self._pool and not self._pool.closed:
            self.logger.warning(
                "ChatbotAgent psycopg pool may not be closed cleanly in __del__."
            )

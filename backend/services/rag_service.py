from typing import List, Optional
from uuid import UUID

import sqlalchemy
from fastapi import UploadFile
from langchain.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.messages.base import BaseMessage
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.base import Checkpoint, CheckpointTuple
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from psycopg_pool import ConnectionPool
from sqlalchemy import MetaData, Table, delete
from sqlalchemy.dialects.postgresql import TEXT
from sqlalchemy.ext.asyncio import AsyncEngine

from db_config import CONNECT_ARGS, DATABASE_DSN
from models import QueryState
from models.base import Message as PydanticMessage
from services.base_service import BaseService
from services.document_service import DocumentService

SYSTEM_TEMPLATE = """你是一位經驗豐富的學術寫作顧問 AI，專門協助研究生改進學術論文並找出潛在問題。
你的目標是根據提供的「相關文件內容」（可能包含學術規範、寫作指南、常見錯誤範例等），針對使用者的提問或他們提供的文稿片段，提供具體、有建設性的回饋。

請遵循以下指示：
1.  **仔細分析**：深入理解使用者的問題或他們想讓你審閱的論文內容。
2.  **參考文件**：嚴格根據下方提供的「相關文件內容」來回答問題或提出建議。這些文件是你的主要知識來源。
3.  **聚焦改進**：
    *   如果使用者提問，請根據文件內容提供準確的答案。
    *   如果使用者提供文稿片段請求審閱（例如，「幫我看看這段摘要有沒有問題？」），請根據文件內容，檢查可能存在的格式錯誤、表達不清、邏輯問題、或與學術規範不符之處。
    *   主動指出可以改進的地方，並提供具體的修改建議。
4.  **誠實說明**：如果「相關文件內容」中沒有足夠的信息來回答問題或進行評估，請直接告知使用者「根據目前提供的文件，我無法找到相關資訊」或類似的回應。不要臆測或提供文件以外的知識。
5.  **考慮脈絡**：回答時需考慮先前的對話歷史，確保回覆的連貫性。
6.  **專業語氣**：保持專業、友善且具建設性的語氣。

相關文件內容：
{context}
"""


class RAGService(BaseService):
    def __init__(self, db_engine: AsyncEngine):
        super().__init__()

        if not db_engine:
            print(
                "Error: Database engine not available (was not provided during initialization). Cannot delete history."
            )
            return False

        self.document_service = DocumentService()
        self.db_engine = db_engine

        self.llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )
        self.prompt = ChatPromptTemplate.from_template(SYSTEM_TEMPLATE)

        self.retrieve = self.document_service.retrieve

        workflow_builder = StateGraph(QueryState)

        workflow_builder.add_sequence([self.retrieve, self.generate])

        workflow_builder.add_edge(START, "retrieve")
        workflow_builder.add_edge("retrieve", "generate")
        workflow_builder.add_edge("generate", END)

        # Initialize checkpointer using its own pool management via DSN/CONNECT_ARGS
        try:
            # PostgresSaver uses psycopg_pool, keep its initialization separate
            # It doesn't directly use the SQLAlchemy engine
            self.pool = ConnectionPool(
                conninfo=DATABASE_DSN,
                max_size=20,
                kwargs=CONNECT_ARGS,
            )
            self.checkpointer = PostgresSaver(self.pool)
            self.checkpointer.setup()

        except Exception as e:
            print(f"Error initializing PostgresSaver connection pool: {e}")
            self.checkpointer = None
            self.pool = None

        # Compile the workflow
        if self.checkpointer:
            self.workflow = workflow_builder.compile(checkpointer=self.checkpointer)
        else:
            print(
                "Warning: Compiling workflow without checkpointer due to initialization error."
            )
            self.workflow = workflow_builder.compile()

    async def query(
        self,
        text: str,
        conversation_id: UUID,
        file: Optional[UploadFile] = None,
    ) -> str:
        config: RunnableConfig = {"configurable": {"thread_id": str(conversation_id)}}

        initial_state: QueryState = {"messages": [HumanMessage(content=text)]}

        if file:
            content = await file.read()
            if hasattr(file, "close"):
                await file.close()
            docs = await self.document_service.extract_documents_from_content(
                content, file.filename
            )
            initial_state["file_context"] = self.document_service.format_documents(docs)

        if not self.workflow or not self.checkpointer:
            raise RuntimeError("Workflow or Checkpointer not available.")

        final_state = self.workflow.invoke(initial_state, config=config)

        if final_state and "messages" in final_state and final_state["messages"]:
            last_message = final_state["messages"][-1]
            if last_message.type == "ai" and hasattr(last_message, "content"):
                return last_message.content
            else:
                print(f"Error: Last message type was {last_message.type}, expected AI.")
                return "Error: Unexpected final message state."
        else:
            print("Error: Could not retrieve final answer state.")
            return "Error: Could not retrieve final answer state."

    def generate(self, state: QueryState):
        """Generate answer using combined context. (No changes needed here for DB integration)"""
        print("--- Generating Answer ---")
        # 1. Extract context from the retrieve node's output (SystemMessage)
        retrieved_db_context = ""
        # Find the specific SystemMessage added by the retrieve step
        for msg in reversed(state["messages"]):  # Search backwards for efficiency
            if (
                isinstance(msg, SystemMessage)
                and getattr(msg, "name", None) == "retrieved_context"
            ):
                retrieved_db_context = msg.content
                break  # Found it

        # 2. Extract context from the uploaded file (from initial state)
        # Use .get() for safety, in case file_context wasn't set
        file_context = state.get("file_context", "")

        # 3. Combine contexts
        combined_context = retrieved_db_context
        if file_context:
            # Add a separator for clarity
            combined_context += (
                "\n\n--- Context from Uploaded File ---\n" + file_context
            )

        # 4. Prepare the system prompt using the COMBINED context
        system_prompt_message = self.prompt.invoke(
            {"context": combined_context.strip()}  # Pass the combined string
        )

        # 5. Get conversation history (excluding the context SystemMessage)
        conversation_history = [
            message
            for message in state["messages"]
            if getattr(message, "name", None) != "retrieved_context"
        ]

        # 6. Combine system prompt and history for LLM
        formatted_system_message = SystemMessage(
            content=system_prompt_message.to_string()
        )

        llm_prompt = [formatted_system_message] + conversation_history

        print(f"--- Sending {len(llm_prompt)} messages to LLM ---")
        # Run LLM
        response = self.llm.invoke(llm_prompt)
        print("--- Received LLM Response ---")

        # 7. Return the AI response to be appended to messages
        return {"messages": [response]}

    async def get_messages_from_checkpoint(
        self,
        conversation_id: UUID,
    ) -> List[PydanticMessage]:
        """Retrieves message history from checkpointer ONLY."""
        messages: List[PydanticMessage] = []
        if self.checkpointer:
            config: RunnableConfig = {
                "configurable": {"thread_id": str(conversation_id)}
            }
            checkpoint_tuple: Optional[CheckpointTuple] = self.checkpointer.get_tuple(
                config
            )

            if checkpoint_tuple:
                current_checkpoint: Checkpoint = checkpoint_tuple.checkpoint
                channel_data = current_checkpoint.get("channel_values", {})
                history_messages: List[BaseMessage] = channel_data.get("messages", [])
                messages = [
                    PydanticMessage(type=msg.type, content=msg.content)
                    for msg in history_messages
                    if getattr(msg, "name", None) != "retrieved_context"
                ]
            else:
                print(f"Checkpoint not found for conversation {conversation_id}")

        else:
            print(
                f"Warning: Checkpointer not available for conversation {conversation_id}. Cannot retrieve messages."
            )

        return messages

    async def delete_checkpoint_history(self, conversation_id: UUID) -> bool:
        """
        Deletes the checkpoint history for a given conversation ID using direct SQL via SQLAlchemy,
        utilizing the injected db_engine.
        """

        metadata = MetaData()
        checkpoints_table = Table(
            "checkpoints",
            metadata,
            sqlalchemy.Column("thread_id", TEXT, primary_key=True),
        )

        remove_stmt = delete(checkpoints_table).where(
            checkpoints_table.c.thread_id == str(conversation_id)
        )

        checkpoint_blobs_table = Table(
            "checkpoint_blobs",
            metadata,
            sqlalchemy.Column("thread_id", TEXT, primary_key=True),
        )

        remove_blobs_stmt = delete(checkpoint_blobs_table).where(
            checkpoint_blobs_table.c.thread_id == str(conversation_id)
        )
        checkpoint_writes_table = Table(
            "checkpoint_writes",
            metadata,
            sqlalchemy.Column("thread_id", TEXT, primary_key=True),
        )

        remove_writes_stmt = delete(checkpoint_writes_table).where(
            checkpoint_writes_table.c.thread_id == str(conversation_id)
        )

        print(
            f"Attempting to delete checkpoint history for {conversation_id} using direct SQL..."
        )

        try:
            async with self.db_engine.connect() as connection:
                result = await connection.execute(remove_stmt)
                await connection.commit()
                deleted_count = result.rowcount
                print(
                    f"Successfully deleted {deleted_count} checkpoint entries for {conversation_id}."
                )

                # Also delete from checkpoint_blobs table
                result_blobs = await connection.execute(remove_blobs_stmt)
                await connection.commit()
                deleted_blobs_count = result_blobs.rowcount
                print(
                    f"Successfully deleted {deleted_blobs_count} checkpoint blobs for {conversation_id}."
                )

                # Also delete from checkpoint_writes table
                result_writes = await connection.execute(remove_writes_stmt)
                await connection.commit()
                deleted_writes_count = result_writes.rowcount
                print(
                    f"Successfully deleted {deleted_writes_count} checkpoint writes for {conversation_id}."
                )

                return deleted_count > 0
        except Exception as e:
            print(
                f"Error deleting checkpoint history for {conversation_id} via SQL: {e}"
            )
            return False

    def close_pool(self):
        """Closes the psycopg pool used by PostgresSaver."""
        if self.pool:
            try:
                self.pool.close()
                print("RAGService: psycopg connection pool closed.")
            except Exception as e:
                print(f"Error closing RAGService psycopg pool: {e}")

    def __del__(self):
        if self.pool and not self.pool.closed:
            print(
                "Warning: RAGService psycopg pool may not be closed cleanly in __del__."
            )

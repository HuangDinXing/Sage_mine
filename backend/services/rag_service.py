from langchain.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from models import Query, QueryState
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
    def __init__(self):
        super().__init__()
        self.document_service = DocumentService()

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

        # Add memory
        memory = MemorySaver()
        self.workflow = workflow_builder.compile(checkpointer=memory)

    async def query(self, query: Query) -> str:
        config = {"configurable": {"thread_id": query.user_id}}
        initial_state: QueryState = {"messages": [HumanMessage(content=query.text)]}

        if query.file:
            # If a file is provided, add it to the initial state
            content = await query.file.read()

            if hasattr(query.file, "close"):
                await query.file.close()

            docs = await self.document_service.extract_documents_from_content(
                content, query.file.filename
            )
            initial_state["file_context"] = self.document_service.format_documents(docs)

        # A simpler way for invoke:
        final_state = self.workflow.invoke(initial_state, config=config)

        # Extract the *last* message from the *final* state's messages list
        if final_state and "messages" in final_state and final_state["messages"]:
            last_message = final_state["messages"][-1]
            # Check if the last message is from the AI
            if last_message.type == "ai" and hasattr(last_message, "content"):
                return last_message.content
            else:
                # Handle cases where the last message isn't the expected AI response
                return f"Error: Last message was type {last_message.type}, expected AI."
        else:
            return "Error: Could not retrieve final answer state."

    def generate(self, state: QueryState):
        """Generate answer using combined context."""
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

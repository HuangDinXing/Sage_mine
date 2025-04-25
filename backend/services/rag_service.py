from langchain.prompts import ChatPromptTemplate
from langchain_community.chat_models import ChatOpenAI
from langgraph.graph import START, StateGraph

from models import State
from services.base_service import BaseService
from services.document_service import DocumentService

SYSTEM_TEMPLATE = """你是一個專業的學術助理，負責回答關於學術論文的問題。
請根據提供的文件內容回答問題。如果無法從文件中找到答案，請誠實地說明。
回答時需考慮先前的對話脈絡，保持連貫性。

相關文件內容：
{context}

請回答以下問題：{question}
"""


class RAGService(BaseService):
    def __init__(self):
        super().__init__()
        self.document_service = DocumentService()
        self.llm = ChatOpenAI(
            temperature=0,
            model_name="microsoft/mai-ds-r1:free",
            api_key=self.config.openai_api_key,
            base_url="https://openrouter.ai/api/v1",
        )
        self.prompt = ChatPromptTemplate.from_template(SYSTEM_TEMPLATE)

    def generate(self, state: State):
        docs_content = "\n\n".join(doc.page_content for doc in state["context"])

        messages = self.prompt.invoke(
            {"question": state["question"], "context": docs_content}
        )
        response = self.llm.invoke(messages)
        return {"answer": response.content}

    async def query(self, question: str) -> str:
        graph_builder = StateGraph(State).add_sequence(
            [self.document_service.retrieve, self.generate]
        )
        graph_builder.add_edge(START, "retrieve")
        graph = graph_builder.compile()

        response = graph.invoke({"question": question})
        return response["answer"]

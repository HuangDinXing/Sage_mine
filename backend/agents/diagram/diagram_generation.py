from typing import List, TypedDict

from langchain_core.documents import Document
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agents.common.notification import Notification
from agents.diagram.mermaid_generation import MermaidGeneration
from agents.self_rag.retriver import SelfRagRetriever
from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService


class DiagramGenerationState(TypedDict):
    query: str
    thesis: PydanticThesis
    context: List[Document]
    result: str


class DiagramGeneration(BaseService):
    def __init__(
        self,
        client_id: str,
        thesis_retriever: SelfRagRetriever,
        mermaid_generation: MermaidGeneration,
        notification: Notification,
    ) -> None:
        super().__init__()

        self.__client_id = client_id
        self.__notification = notification
        self.__thesis_retriever = thesis_retriever
        self.__mermaid_generation = mermaid_generation
        self.__workflow = self.__create_workflow()

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(DiagramGenerationState)

        workflow_builder.add_node("retrieve", self.__retrieve)
        workflow_builder.add_node("generate", self.__generate)

        workflow_builder.add_edge(START, "retrieve")
        workflow_builder.add_edge("retrieve", "generate")
        workflow_builder.add_edge("generate", END)

        compiled_workflow = workflow_builder.compile()

        return compiled_workflow

    async def ainvoke(self, query: str, thesis: PydanticThesis) -> str:
        try:
            initial_state: DiagramGenerationState = {
                "query": query,
                "thesis": thesis,
                "context": [],
                "result": "",
            }

            final_state: DiagramGenerationState = await self.__workflow.ainvoke(
                initial_state
            )

            result = final_state.get("result", "")

            return result

        except Exception as e:
            error_msg = f"Thesis diagram generation failed: {str(e)}"

            self.logger.error(error_msg, exc_info=True)

            await self.__notification.send_error(self.__client_id, error_msg)

            return error_msg

    async def __retrieve(self, state: DiagramGenerationState) -> DiagramGenerationState:
        context = await self.__thesis_retriever.retrieve(
            state.get("query"), thesis=state.get("thesis")
        )

        state.update({"context": context})

        return state

    async def __generate(self, state: DiagramGenerationState) -> DiagramGenerationState:
        context = "\n\n".join(doc.page_content for doc in state.get("context", []))

        result = await self.__mermaid_generation.ainvoke(state.get("query"), context)

        result = f"<diagram>{result}</diagram>"

        state.update({"result": result})

        await self.__notification.send_message(self.__client_id, result)

        return state

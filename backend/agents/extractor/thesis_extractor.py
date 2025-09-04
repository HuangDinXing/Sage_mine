from typing import TYPE_CHECKING, Optional

from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langsmith import traceable

from agents.extractor.data_extractor import ThesisExtraction
from services.base_service import BaseService


class ThesisExtractionState(MessagesState):
    content: str
    extracted_data: Optional["ThesisExtraction"] = None


class ThesisExtractor(BaseService):
    def __init__(self):
        super().__init__()
        # 延遲導入避免循環依賴
        from .data_extractor import data_extractor

        self._data_extractor = data_extractor
        self._workflow = self._create_workflow()

    def _create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(ThesisExtractionState)

        workflow_builder.add_node("extract_data", self._extract_data_node)

        workflow_builder.add_edge(START, "extract_data")
        workflow_builder.add_edge("extract_data", END)

        return workflow_builder.compile()

    @traceable
    async def extract_thesis_data(self, content: str):
        self._validate_input(content)

        initial_state: ThesisExtractionState = {
            "content": content,
        }

        try:
            final_state: ThesisExtractionState = await self._workflow.ainvoke(
                initial_state,
            )
            return final_state["extracted_data"]
        except Exception as e:
            self.logger.error(
                f"Error occurred while extracting thesis data: {e}",
                exc_info=True,
            )
            msg = f"Thesis data extraction failed: {e!s}"
            raise Exception(msg) from e

    async def _extract_data_node(
        self,
        state: ThesisExtractionState,
    ) -> ThesisExtractionState:
        self.logger.info("---EXTRACT DATA---")

        try:
            state["extracted_data"] = await self._data_extractor.extract(
                state["content"],
            )
            return state
        except Exception as e:
            self.logger.error(f"Data extraction failed: {e}", exc_info=True)
            msg = f"Data extraction stage failed: {e!s}"
            raise Exception(msg) from e

    def _validate_input(self, markdown_content: str) -> None:
        if not markdown_content or not markdown_content.strip():
            msg = "Input markdown content cannot be empty"
            raise ValueError(msg)

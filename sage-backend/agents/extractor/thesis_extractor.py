from typing import Any

from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langsmith import traceable

from agents.extractor.data_extractor import DataExtractor, ThesisExtraction
from models.provider.provider import ProviderConfig
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ThesisDataExtractionError(Exception):
    """Exception raised when thesis data extraction fails."""


class ThesisExtractionState(MessagesState):
    content: str
    provider_config: ProviderConfig
    extracted_data: ThesisExtraction | None


class ThesisExtractor:
    def __init__(self, data_extractor: DataExtractor):
        self._data_extractor = data_extractor
        self._workflow = self._create_workflow()

    def _create_workflow(self) -> CompiledStateGraph[Any, Any, Any, Any]:
        workflow_builder = StateGraph(ThesisExtractionState)

        workflow_builder.add_node("extract_data", self._extract_data_node)

        workflow_builder.add_edge(START, "extract_data")
        workflow_builder.add_edge("extract_data", END)

        return workflow_builder.compile()

    @traceable
    async def extract_thesis_data(
        self,
        content: str,
        provider_config: ProviderConfig,
    ) -> ThesisExtraction | None:
        self._validate_input(content)

        initial_state: ThesisExtractionState = {
            "messages": [],
            "content": content,
            "provider_config": provider_config,
            "extracted_data": None,
        }

        try:
            final_state = await self._workflow.ainvoke(
                initial_state,
            )
        except Exception as e:
            logger.exception(
                "thesis_data_extraction_failed",
                error=str(e),
            )
            msg = f"Thesis data extraction failed: {e!s}"
            raise ThesisDataExtractionError(msg) from e
        else:
            extracted_data: ThesisExtraction | None = final_state["extracted_data"]
            return extracted_data

    async def _extract_data_node(
        self,
        state: ThesisExtractionState,
    ) -> ThesisExtractionState:
        logger.info("extract_data_node_started")

        try:
            state["extracted_data"] = await self._data_extractor.extract(
                state["content"],
                state["provider_config"],
            )
        except Exception as e:
            logger.exception("data_extraction_failed", error=str(e))
            msg = f"Data extraction stage failed: {e!s}"
            raise ThesisDataExtractionError(msg) from e
        else:
            return state

    def _validate_input(self, markdown_content: str) -> None:
        if not markdown_content or not markdown_content.strip():
            msg = "Input markdown content cannot be empty"
            raise ValueError(msg)

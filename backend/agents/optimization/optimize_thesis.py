"""Thesis optimization workflow module.

This module provides the OptimizeThesis class which orchestrates the complete
thesis optimization process, including analysis, modification generation,
and client notification through a structured workflow.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agents.common.notification import Notification
from agents.optimization.modification_analyzer import ModificationAnalyzer
from agents.optimization.optimizer import Optimizer
from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService


class OptimizeThesisState(TypedDict):
    """State definition for the thesis optimization workflow.

    Attributes:
        thesis (PydanticThesis): The thesis document to be optimized.
        result (str): The optimization analysis result/report.
    """

    thesis: PydanticThesis
    result: str


class OptimizeThesis(BaseService):
    """Orchestrates the complete thesis optimization workflow.

    This class manages a multi-step optimization process that analyzes thesis content,
    generates optimization recommendations, creates modification operations, and
    notifies clients of results through WebSocket connections.

    The workflow consists of:
    1. Content optimization analysis
    2. Modification operation generation
    3. Client notification with results

    Attributes:
        __client_id (str): WebSocket client identifier for notifications.
        __notification (Notification): Service for sending notifications to clients.
        __workflow (CompiledStateGraph): LangGraph workflow for orchestration.
        __optimizer (Optimizer): Service for generating optimization analysis.
        __modification_analyzer (ModificationAnalyzer): Service for creating operations.
    """

    def __init__(
        self,
        client_id: str,
        optimizer: Optimizer,
        modification_analyzer: ModificationAnalyzer,
        notification: Notification,
    ) -> None:
        """Initialize the OptimizeThesis workflow.

        Args:
            client_id (str): WebSocket client identifier for sending notifications.
            optimizer (Optimizer): Service for analyzing and optimizing thesis content.
            modification_analyzer (ModificationAnalyzer): Service for generating
                structured modification operations.
            notification (Notification): Service for sending notifications to clients.
        """
        super().__init__()

        self.logger.info(
            "Initializing OptimizeThesis workflow for client: %s", client_id,
        )

        self.__client_id = client_id
        self.__notification = notification
        self.__optimizer = optimizer
        self.__modification_analyzer = modification_analyzer

        try:
            self.__workflow = self.__create_workflow()
            self.logger.info(
                "OptimizeThesis workflow initialized successfully for client: %s",
                client_id,
            )
        except Exception as e:
            self.logger.error(
                "Failed to initialize OptimizeThesis workflow for client %s: %s",
                client_id,
                str(e),
                exc_info=True,
            )
            raise

    def __create_workflow(self) -> CompiledStateGraph:
        """Create the optimization workflow graph.

        Sets up a LangGraph workflow with nodes for optimization and
        modification operation generation, connected in sequence.

        Returns:
            CompiledStateGraph: Compiled workflow ready for execution.

        Raises:
            Exception: If workflow compilation fails.
        """
        self.logger.debug("Creating optimization workflow graph")

        try:
            workflow_builder = StateGraph(OptimizeThesisState)

            # Add workflow nodes
            workflow_builder.add_node("optimize", self.__optimize)
            workflow_builder.add_node(
                "create_modification_operations", self.__create_modification_operations,
            )

            # Define workflow edges
            workflow_builder.add_edge(START, "optimize")
            workflow_builder.add_edge("optimize", "create_modification_operations")
            workflow_builder.add_edge("create_modification_operations", END)

            compiled_workflow = workflow_builder.compile()
            self.logger.debug("Optimization workflow compiled successfully")

            return compiled_workflow

        except Exception as e:
            self.logger.error(
                "Failed to create optimization workflow: %s", str(e), exc_info=True,
            )
            raise

    async def ainvoke(self, thesis: PydanticThesis) -> str:
        """Execute the complete thesis optimization workflow.

        Validates the thesis content, runs the optimization workflow,
        and returns the optimization analysis results.

        Args:
            thesis (PydanticThesis): The thesis document to optimize.

        Returns:
            str: Optimization analysis result or error message.
        """
        self.logger.info(
            "Starting thesis optimization for thesis ID: %s, title: '%s'",
            getattr(thesis, "id", "unknown"),
            getattr(thesis, "title", "unknown"),
        )

        try:
            # Validate thesis content before processing
            self.__validate_thesis_content(thesis)

            self.logger.debug(
                "Thesis validation passed, content length: %d",
                len(thesis.content) if thesis.content else 0,
            )

            initial_state: OptimizeThesisState = {
                "thesis": thesis,
                "result": "",
            }

            self.logger.debug("Invoking optimization workflow")
            final_state: OptimizeThesisState = await self.__workflow.ainvoke(
                initial_state,
            )

            result = final_state.get("result", "")
            self.logger.info(
                "Thesis optimization completed successfully, result length: %d",
                len(result),
            )

            return result

        except Exception as e:
            error_msg = f"優化過程中發生錯誤 - 論文ID: {getattr(thesis, 'id', 'unknown')}, 錯誤: {e!s}"
            self.logger.error(
                "Thesis optimization failed: %s", error_msg, exc_info=True,
            )
            return error_msg

    def __validate_thesis_content(self, thesis: PydanticThesis) -> None:
        """Validate thesis content before optimization.

        Ensures the thesis has valid content that can be processed
        for optimization analysis.

        Args:
            thesis (PydanticThesis): The thesis to validate.

        Raises:
            ValueError: If thesis content is invalid or empty.
        """
        if not thesis:
            msg = "論文物件為空，無法進行優化分析"
            raise ValueError(msg)

        if not hasattr(thesis, "content") or not thesis.content:
            msg = "論文內容為空，無法進行優化分析"
            raise ValueError(msg)

        if not isinstance(thesis.content, str) or thesis.content.strip() == "":
            msg = "論文內容格式無效或為空白，無法進行優化分析"
            raise ValueError(msg)

        self.logger.debug(
            "Thesis content validation passed: %d characters", len(thesis.content),
        )

    async def __optimize(self, state: OptimizeThesisState) -> OptimizeThesisState:
        """Execute thesis optimization analysis.

        Runs the optimization analysis on the thesis content and updates
        the state with results. Sends results to the client via notification.

        Args:
            state (OptimizeThesisState): Current workflow state.

        Returns:
            OptimizeThesisState: Updated state with optimization results.
        """
        thesis = state.get("thesis")
        thesis_info = f"ID: {getattr(thesis, 'id', 'unknown')}, Title: '{getattr(thesis, 'title', 'unknown')}'"

        self.logger.info("Starting optimization analysis for thesis - %s", thesis_info)

        try:
            # Run optimization analysis
            optimization_result = await self.__optimizer.ainvoke(thesis)

            if not optimization_result or not isinstance(optimization_result, str):
                msg = "優化分析返回無效結果"
                raise ValueError(msg)

            state["result"] = optimization_result

            self.logger.info(
                "Optimization analysis completed successfully for thesis - %s, result length: %d",
                thesis_info,
                len(optimization_result),
            )

            # Send results to client
            await self.__notification.send_message(
                self.__client_id, optimization_result,
            )

            self.logger.debug(
                "Optimization results sent to client: %s", self.__client_id,
            )

        except Exception as e:
            error_msg = f"論文優化分析失敗 - {thesis_info}: {e!s}"
            state["result"] = error_msg

            self.logger.error(
                "Optimization analysis failed for thesis - %s: %s",
                thesis_info,
                str(e),
                exc_info=True,
            )

            # Notify client of error
            await self.__notification.send_message(self.__client_id, error_msg)

        return state

    async def __create_modification_operations(
        self, state: OptimizeThesisState,
    ) -> OptimizeThesisState:
        """Generate structured modification operations from optimization results.

        Analyzes the optimization results and creates structured operations
        that can be applied to modify the thesis content. Sends operations
        to the client via notification.

        Args:
            state (OptimizeThesisState): Current workflow state with optimization results.

        Returns:
            OptimizeThesisState: Updated state (no modifications to state in this step).
        """
        optimization_result = state.get("result", "")

        self.logger.info(
            "Starting modification operation generation for client: %s, result length: %d",
            self.__client_id,
            len(optimization_result),
        )

        try:
            if not optimization_result:
                self.logger.warning(
                    "No optimization result available for operation generation",
                )
                await self.__notification.send_operations(self.__client_id, [])
                return state

            # Generate modification operations
            modifications = await self.__modification_analyzer.ainvoke(
                optimization_result,
            )

            if not modifications or not hasattr(modifications, "operations"):
                self.logger.warning("ModificationAnalyzer returned invalid result")
                await self.__notification.send_operations(self.__client_id, [])
                return state

            operation_count = len(modifications.operations)
            self.logger.info(
                "Generated %d modification operations for client: %s",
                operation_count,
                self.__client_id,
            )

            # Convert to dict list for JSON-RPC transmission
            operations_dict = modifications.to_dict_list()

            # Send operations to client
            await self.__notification.send_operations(self.__client_id, operations_dict)

            self.logger.debug(
                "Modification operations sent to client: %s", self.__client_id,
            )

        except Exception as e:
            error_msg = f"修改操作生成失敗 - 客戶端: {self.__client_id}: {e!s}"

            self.logger.error(
                "Failed to generate modification operations for client %s: %s",
                self.__client_id,
                str(e),
                exc_info=True,
            )

            # Notify client of error
            await self.__notification.send_error(self.__client_id, error_msg)

        return state

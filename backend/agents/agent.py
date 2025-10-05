from typing import Any
from uuid import UUID

from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.tools.base import BaseTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.graph import CompiledGraph
from langgraph.prebuilt import ToolNode
from langsmith import traceable

from agents.common.agent_utils import build_workflow_config, is_tool_call_message
from agents.common.checkpoint_manager import CheckpointManager
from agents.common.models import AgentModel
from agents.common.notification import Notification
from models.thesis.thesis import Thesis
from utils import logger


class AgentState(MessagesState):
    thesis: Thesis
    client_id: str


class AgentError(Exception):
    pass


class AgentInitializationError(AgentError):
    pass


class InvalidInputError(AgentError):
    pass


SYSTEM_PROMPT = """<role>你是一位專門協助學術論文寫作的AI Agent, 幫助使用者撰寫論文、解答論文相關問題, 並提供專業建議。</role>

<instructions>
1. 請勿向使用者要求提供論文內容, 請使用工具取得所需資訊。
2. 如果是從工具取得的資訊, 請直接引用, 維持縮排等完整內容, 不要進行改寫。
3. 請在最後的回答中進行總結, 並且詢問使用者需要什麼其他協助。
</instructions>
"""


class Agent:
    def __init__(
        self,
        notification: Notification,
        model: AgentModel,
        checkpoint_manager: CheckpointManager,
    ) -> None:
        self.__notification = notification
        self.__checkpoint_manager = checkpoint_manager
        self.__tools = self.__load_tools()
        self.__llm_with_tools = model.bind_tools(self.__tools)
        self.__workflow = self.__create_workflow()

    def __load_tools(self) -> list[BaseTool]:
        from agents.diagram.tool import generate_diagram_tool  # noqa: PLC0415
        from agents.diff_to_operation import diff_to_operation_tool  # noqa: PLC0415
        from agents.image_reader.tool import read_image_tool  # noqa: PLC0415
        from agents.mistakes_analysis import mistakes_analysis_tool  # noqa: PLC0415
        from agents.paragraph_checker import check_paragraph_tool  # noqa: PLC0415
        from agents.retrieval import thesis_retrieval_tool  # noqa: PLC0415
        from agents.self_rag.tool import self_rag_tool  # noqa: PLC0415

        return [
            self_rag_tool,
            mistakes_analysis_tool,
            generate_diagram_tool,
            diff_to_operation_tool,
            thesis_retrieval_tool,
            read_image_tool,
            check_paragraph_tool,
        ]

    def __create_workflow(self) -> CompiledGraph:
        workflow_builder = StateGraph(AgentState)

        workflow_builder.add_node("agent", self.__agent_node)
        workflow_builder.add_node("tools", ToolNode(self.__tools))

        workflow_builder.add_edge(START, "agent")
        workflow_builder.add_conditional_edges(
            "agent",
            self.__check_tool_usage,
            {
                "tools": "tools",
                END: END,
            },
        )
        workflow_builder.add_edge("tools", "agent")

        return workflow_builder.compile(
            checkpointer=self.__checkpoint_manager.get_checkpointer(),
        )

    @traceable
    async def __agent_node(self, state: AgentState) -> dict[str, Any]:
        messages = state.get("messages", [])
        client_id = state.get("client_id", "")

        response = await self.__llm_with_tools.ainvoke(messages)

        if response.content:
            await self.__notification.send_message(client_id, str(response.content))

        return {"messages": [*messages, response]}

    def __check_tool_usage(self, state: AgentState) -> str:
        messages = state.get("messages", [])

        if not messages:
            return END

        latest_message = messages[-1]

        if is_tool_call_message(latest_message):
            return "tools"

        return END

    async def __build_messages(
        self,
        message: str,
        conversation_id: UUID,
    ) -> list[AnyMessage]:
        history_messages = await self.__checkpoint_manager.get_messages(
            conversation_id,
        )

        if history_messages:
            return [*history_messages, HumanMessage(content=message)]

        return [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=message),
        ]

    async def chat(
        self,
        message: str,
        client_id: str,
        conversation_id: UUID,
        thesis: Thesis,
    ) -> None:
        try:
            messages = await self.__build_messages(message, conversation_id)

            initial_state: AgentState = {
                "messages": messages,
                "thesis": thesis,
                "client_id": client_id,
            }

            await self.__workflow.ainvoke(
                input=initial_state,
                config=build_workflow_config(conversation_id),
            )
        except Exception as e:
            error_context = f"Client: {client_id}, Conversation: {conversation_id}"

            logger.error(
                "Chat processing error - %s: %s",
                error_context,
                str(e),
                exc_info=True,
            )

            await self.__notification.send_error(
                client_id,
                "處理您的請求時發生錯誤,請稍後再試",
            )

            raise

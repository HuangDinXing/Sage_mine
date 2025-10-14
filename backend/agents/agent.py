from typing import Any
from uuid import UUID

from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools.base import BaseTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Send
from langgraph.utils.runnable import RunnableCallable
from langmem.short_term import RunningSummary, SummarizationNode
from langsmith import traceable

from agents.common.agent_utils import build_workflow_config, is_tool_call_message
from agents.common.checkpoint_manager import CheckpointManager
from agents.common.models import AgentModel
from agents.common.notification import Notification
from models.thesis.thesis import Thesis
from utils import Config, logger


class AgentState(MessagesState):
    thesis: Thesis
    client_id: str
    summarized_messages: list[AnyMessage]
    context: dict[str, RunningSummary]


SYSTEM_PROMPT = """<role>你是一位專門協助學術論文寫作的AI Agent, 幫助使用者撰寫論文、解答論文相關問題, 並提供專業建議。</role>

<instructions>
1. 請勿向使用者要求提供論文內容, 請使用工具取得所需資訊。
2. 請在最後的回答中總結目前執行的動作, 並且詢問使用者需要什麼其他協助。
</instructions>
"""


class Agent:
    def __init__(
        self,
        notification: Notification,
        model: AgentModel,
        summarization_model: AgentModel,
        checkpoint_manager: CheckpointManager,
        config: Config,
    ) -> None:
        self.__notification = notification
        self.__checkpoint_manager = checkpoint_manager
        self.__tools = self.__load_tools()
        self.__tool_node = ToolNode(self.__tools)
        self.__summarization_node = SummarizationNode(
            model=summarization_model,
            max_tokens=config.max_tokens,
            max_summary_tokens=config.max_summary_tokens,
        )
        self.__agent_model = self.__build_agent_model(model)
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

    def __build_agent_model(self, model: AgentModel):
        prompt_runnable = RunnableCallable(
            lambda state: [
                SystemMessage(content=SYSTEM_PROMPT),
                *state.get("summarized_messages", state.get("messages", [])),
            ],
            name="Prompt",
        )

        llm_with_tools = model.bind_tools(self.__tools)

        return prompt_runnable | llm_with_tools

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(AgentState)

        workflow_builder.add_node("summarization", self.__summarization_node)
        workflow_builder.add_node("agent", self.__agent_node)
        workflow_builder.add_node("tools", self.__tool_node)

        workflow_builder.add_edge(START, "summarization")
        workflow_builder.add_edge("summarization", "agent")

        workflow_builder.add_conditional_edges(
            "agent",
            self.__check_tool_usage,
            {
                "tools": "tools",
                END: END,
            },
        )

        workflow_builder.add_edge("tools", "summarization")

        return workflow_builder.compile(
            checkpointer=self.__checkpoint_manager.get_checkpointer(),
        )

    @traceable
    async def __agent_node(self, state: AgentState) -> dict[str, Any]:
        messages = state.get("messages")
        client_id = state.get("client_id")

        current_message = messages[-1]
        if isinstance(current_message, ToolMessage):
            await self.__notification.send_message(
                client_id,
                str(current_message.content),
            )

        response = await self.__agent_model.ainvoke(state)

        await self.__notification.send_message(client_id, str(response.content))

        return {"messages": [response]}

    def __check_tool_usage(self, state: AgentState) -> str | list[Send]:
        messages = state.get("messages")

        if not messages:
            return END

        latest_message = messages[-1]

        if is_tool_call_message(latest_message):
            tool_calls = [
                self.__tool_node.inject_tool_args(call, state, None)
                for call in latest_message.tool_calls
            ]
            return [Send("tools", [tool_call]) for tool_call in tool_calls]

        return END

    async def chat(
        self,
        message: str,
        client_id: str,
        conversation_id: UUID,
        thesis: Thesis,
    ) -> None:
        try:
            initial_state: AgentState = {
                "messages": [HumanMessage(content=message)],
                "thesis": thesis,
                "client_id": client_id,
                "context": {},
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

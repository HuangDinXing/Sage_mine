from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Send

from agents.common.agent_utils import is_tool_call_message
from agents.common.models import AgentModel
from agents.image_reader.tool import check_image_tool
from agents.retrieval import thesis_retrieval_tool
from agents.retrieval.tool import (
    thesis_formula_search_tool,
    thesis_image_search_tool,
    thesis_line_context_tool,
    thesis_toc_tool,
)
from agents.style_reader import read_thesis_style_tool
from agents.style_reader.tool import (
    detect_cross_page_images_tool,
    detect_cross_page_tables_tool,
)
from utils import logger

TASK_AGENT_PROMPT = """<role>你是一位助手，請完成<task>中的任務，並將得到的資訊輸出，如果沒辦法完成任務，請說明原因。</role>

<instructions>
- <context>標籤中描述了整個計畫的背景資訊。
- 回傳的資訊需確保有上下文，幫助產生詳細的論文修改建議。
</instructions>
"""


class TaskAgentState(MessagesState):
    thesis_id: str


class TaskAgent:
    def __init__(self, model: AgentModel) -> None:
        self.__tools = [
            thesis_retrieval_tool,
            thesis_image_search_tool,
            thesis_line_context_tool,
            thesis_formula_search_tool,
            thesis_toc_tool,
            check_image_tool,
            read_thesis_style_tool,
            detect_cross_page_images_tool,
            detect_cross_page_tables_tool,
        ]
        self.__tool_node = ToolNode(self.__tools)
        self.__llm_with_tools = model.bind_tools(self.__tools)
        self.__workflow = self.__create_workflow()

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(TaskAgentState)

        workflow_builder.add_node("agent", self.__agent_node)
        workflow_builder.add_node("tools", self.__tool_node)

        workflow_builder.add_edge(START, "agent")
        workflow_builder.add_conditional_edges(
            "agent",
            self.__should_continue,
            {
                "tools": "tools",
                END: END,
            },
        )
        workflow_builder.add_edge("tools", "agent")

        return workflow_builder.compile()

    async def __agent_node(self, state: TaskAgentState) -> TaskAgentState:
        messages = state.get("messages", [])

        response = await self.__llm_with_tools.ainvoke(messages)

        return {"messages": [response]}

    def __should_continue(self, state: TaskAgentState) -> str | list[Send]:
        messages = state.get("messages", [])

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

    async def ainvoke(
        self,
        task: str,
        thesis_id: str,
        context: str = "",
    ) -> str:
        try:
            initial_state: TaskAgentState = {
                "thesis_id": thesis_id,
                "messages": [
                    SystemMessage(TASK_AGENT_PROMPT),
                    HumanMessage(
                        [f"<task>{task}</task>", f"<context>{context}</context>"],
                    ),
                ],
            }

            response: TaskAgentState = await self.__workflow.ainvoke(
                input=initial_state,
                config={
                    "recursion_limit": 30,
                },
            )

            return self.__extract_result(response)
        except GraphRecursionError as e:
            logger.warning(
                f"Task Agent reached recursion limit for task: {task[:10]}...",
            )
            return "Reached recursion limit, cannot complete the task."
        except Exception as e:
            logger.error(
                f"Task Agent failed for task: {task[:10]}... Error: {e!s}",
                exc_info=True,
            )

            return f"Task Agent failed due to error: {e!s}"

    def __extract_result(self, response: TaskAgentState) -> str:
        final_messages: list[AnyMessage] = response.get("messages")

        if not final_messages:
            return "No response generated."

        last_message = final_messages[-1]

        result = str(last_message.content)

        if result.strip() == "":
            return "No response generated."

        return result

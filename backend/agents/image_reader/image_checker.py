from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Send

from agents.common.agent_utils import is_tool_call_message
from agents.common.models import AgentModel
from agents.image_reader.image_reader import ImageReader
from agents.image_reader.tool import assess_image_quality_tool
from utils import logger


class ImageCheckerState(MessagesState):
    image_url: str


class ImageChecker:
    def __init__(self, model: AgentModel, image_reader: ImageReader):
        self.__tools = [assess_image_quality_tool]
        self.__tool_node = ToolNode(self.__tools)
        self.__llm_with_tools = model.bind_tools(self.__tools)
        self.__workflow = self.__create_workflow()
        self.__image_reader = image_reader

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(ImageCheckerState)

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

    async def __agent_node(self, state: ImageCheckerState) -> ImageCheckerState:
        messages = state.get("messages", [])

        response = await self.__llm_with_tools.ainvoke(messages)

        return {"messages": [response]}

    def __should_continue(self, state: ImageCheckerState) -> str | list[Send]:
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

    async def check_image(
        self,
        image_url: str,
        request: str,
        context: str,
        return_description: str,
    ) -> str:
        try:
            img = await self.__image_reader.get_image_base64(
                path_or_url=image_url,
            )

            system_prompt = SystemMessage(f"""# 角色: 論文圖片檢查專家

你是一位專業的學術論文審查專家, 專門負責檢查論文中的圖片是否符合要求。

## 檢查要求
{request}

## 上下文資訊
{context}

## 預期的回傳資訊描述
{return_description}

## 輸出規則
請仔細分析圖片, 並提供清晰、具體的評估結果。你的回答應該:
1. 直接針對「檢查要求」進行評估
2. 考慮「上下文資訊」中提供的背景
3. 請依照「預期的回傳資訊描述」來組織你的回答

請開始你的分析:""")

            message = HumanMessage(
                content=[
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": img,
                        },
                    },
                ],
            )

            initial_state: ImageCheckerState = {
                "image_url": image_url,
                "messages": [system_prompt, message],
            }

            response: ImageCheckerState = await self.__workflow.ainvoke(
                input=initial_state,
                config={
                    "recursion_limit": 30,
                },
            )

            return self.__extract_result(response)
        except GraphRecursionError as e:
            logger.warning(
                f"Image Checker reached recursion limit for image: {image_url}",
            )
            return "Reached recursion limit, cannot complete the image check."
        except Exception as e:
            logger.error(
                f"Image Checker failed for image: {image_url}. Error: {e!s}",
                exc_info=True,
            )
            raise

    def __extract_result(self, response: ImageCheckerState) -> str:
        final_messages: list[AnyMessage] = response.get("messages")

        if not final_messages:
            return "No response generated."

        last_message = final_messages[-1]

        result = str(last_message.content)

        if result.strip() == "":
            return "No response generated."

        return result

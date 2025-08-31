from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from containers import ApplicationContainer
from models.base import ChatbotState


@tool(parse_docstring=True)
@inject
async def generate_diagram_tool(
    query: str, state: Annotated[ChatbotState, InjectedState],
) -> str:
    """Diagram生成工具

    Args:
        query: 用戶的問題或請求，用於生成Diagram.
    """
    container = ApplicationContainer()

    diagram_generation = container.diagram_generation(client_id=state.get("client_id"))

    return await diagram_generation.ainvoke(query, state.get("thesis"))

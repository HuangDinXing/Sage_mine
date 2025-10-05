from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from agents import AgentState


@tool(parse_docstring=True)
@inject
async def generate_diagram_tool(
    query: str,
    state: Annotated[AgentState, InjectedState],
) -> str:
    """Diagram生成工具

    Args:
        query: 用戶的問題或請求，用於生成Diagram.
        state (AgentState): 注入的狀態物件，包含論文和其他上下文資訊。

    Returns:
        str: Mermaid格式的Diagram文本
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    thesis = state.get("thesis")
    assert thesis is not None, "Thesis is required in state"

    container = ApplicationContainer()

    diagram_generation = container.diagram_generation(client_id=state.get("client_id"))

    return await diagram_generation.ainvoke(query, thesis)

from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from containers import ApplicationContainer
from models.base import ChatbotState


@tool(parse_docstring=True)
@inject
async def self_rag_tool(
    query: str,
    state: Annotated[ChatbotState, InjectedState],
) -> str:
    """用於基於論文內容進行問答的工具

    Args:
        query: 用戶關於論文的問題
        state (ChatbotState): 注入的狀態物件，包含論文和其他上下文資訊。

    Returns:
        str: 基於論文內容的回答
    """
    thesis = state.get("thesis")
    assert thesis is not None, "Thesis is required in state"

    container = ApplicationContainer()

    self_rag = container.self_rag()

    return await self_rag.run(query, thesis)

from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.documents import Document
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.base import ChatbotState


@tool(parse_docstring=True)
@inject
async def thesis_retrieval_tool(
    query: str,
    state: Annotated[ChatbotState, InjectedState],
    k: int = 4,
) -> list[Document]:
    """用於補充論文上下文資訊的工具。

    Args:
        query (str): 用於檢索的查詢字串, 通常是章節標題或關鍵詞。
        state (ChatbotState): 注入的狀態物件, 包含論文和其他上下文資訊。
        k (int, optional): 要檢索的相關片段數量. Defaults to 4.

    Returns:
        str: 返回與查詢相關的論文內容片段。
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    thesis = state.get("thesis")
    assert thesis is not None, "Thesis is required in state"

    container = ApplicationContainer()

    thesis_retriever = container.thesis_retriever()

    return await thesis_retriever.ainvoke(query=query, thesis_id=str(thesis.id), k=k)

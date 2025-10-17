from typing import Annotated, Any

from dependency_injector.wiring import inject
from langchain_core.documents import Document
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState


@tool(parse_docstring=True)
@inject
async def thesis_retrieval_tool(
    query: str | list[str],
    state: Annotated[dict[str, Any], InjectedState],
    k: int = 4,
) -> list[Document]:
    """根據語義檢索論文相關內容的工具。

    **何時使用此工具**:
    - 當需要查找論文中特定章節、主題或概念的詳細內容時
    - 當使用者詢問論文的具體內容、方法、結果或討論時
    - 當需要確認論文中是否提及某個關鍵詞或概念時
    - 當需要跨多個章節收集資訊以回答複雜問題時

    **查詢模式**:

    **單一查詢** (str):
    使用單一關鍵字或短語進行檢索, 適合查找特定主題或章節。
    - 章節名稱: "緒論"、"研究方法"、"結果與討論"
    - 概念關鍵詞: "問題定義"、"研究假設"、"實驗設計"
    - 專業術語: "深度學習"、"統計分析"、"資料前處理"

    **多查詢** (list[str]):
    同時檢索多個不同主題或章節, 適合需要綜合多方面資訊的場景。
    - 跨章節查詢: ["緒論", "研究方法", "實驗結果"]
    - 多概念查詢: ["研究動機", "研究目的", "研究問題"]
    - 混合查詢: ["文獻回顧", "理論基礎", "相關研究"]

    Args:
        query: 檢索的查詢內容。可以是單一查詢字串或多查詢列表。
            單一查詢範例為 "研究方法"，
            多查詢範例為 ["緒論", "研究動機", "文獻探討"]。
        state: 狀態物件 (自動注入, 無需手動處理)。
        k: 每個查詢返回的相關片段數量。預設為 4。

    Returns:
        list[Document]: 論文相關內容片段列表, 每個片段包含原始文字和元數據。
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    thesis_id = None

    if "thesis" in state and state["thesis"] is not None:
        thesis_id = str(state["thesis"].id)
    elif "thesis_id" in state:
        thesis_id = state["thesis_id"]

    if thesis_id is None:
        msg = "Thesis ID not found in state"
        raise ValueError(msg)

    container = ApplicationContainer()
    thesis_vector = container.thesis_vector()

    return await thesis_vector.search(query=query, thesis_id=thesis_id, k=k)

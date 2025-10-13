from typing import Annotated, Any

from dependency_injector.wiring import inject
from langchain_core.documents import Document
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState


@tool(parse_docstring=True)
@inject
async def thesis_retrieval_tool(
    query: str,
    state: Annotated[dict[str, Any], InjectedState],
    k: int = 4,
) -> list[Document]:
    """用於取得論文內容的工具。

    這個工具可以根據查詢檢索論文的相關章節和內容。支援多種查詢方式:
    - 章節名稱: 例如「緒論」、「研究方法」、「實驗結果」
    - 關鍵詞: 例如「問題定義」、「公式」、「圖表」
    - 具體內容: 例如「駕駛行為」、「資料集」

    Args:
        query (str): 用於檢索的查詢字串, 通常是章節標題或關鍵詞。
        state (dict): 注入的狀態物件, 自動從當前 workflow 的 state 獲取。
        k (int, optional): 要檢索的相關片段數量。預設為 4, 可根據需要調整(1-10)。

    Returns:
        list[Document]: 返回與查詢相關的論文內容片段列表。每個 Document 包含:
            - page_content: 論文片段內容
            - metadata: 包含章節資訊、位置等元數據
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    # Support multiple state types
    # AgentState has 'thesis' (Thesis object)
    # TaskAgentState, RuleAgentState, MistakesAnalysisState have 'thesis_id' (str)
    thesis_id = None

    if "thesis" in state and state["thesis"] is not None:
        # AgentState
        thesis_id = str(state["thesis"].id)
    elif "thesis_id" in state:
        # MistakesAnalysisState, RuleAgentState, TaskAgentState
        thesis_id = state["thesis_id"]

    if thesis_id is None:
        msg = "Thesis ID not found in state"
        raise ValueError(msg)

    container = ApplicationContainer()
    thesis_retriever = container.thesis_retriever()

    return await thesis_retriever.ainvoke(query=query, thesis_id=thesis_id, k=k)

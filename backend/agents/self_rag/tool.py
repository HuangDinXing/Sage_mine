from typing import Annotated

from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from containers import ApplicationContainer
from models.base import ChatbotState

TOOL_PROMPT = """論文內容的智能問答工具

## 調用時機
- 用戶詢問與論文相關的具體問題
- 需要查找論文中的特定內容、概念或數據
- 要求基於論文內容的詳細說明或解釋
- 需要論文內容摘要或分析時

## 輸入參數
- query: 用戶關於論文的問題（支援中英文）

## 輸出特點
- 基於論文實際內容的準確回答
- 經過相關性與真實性驗證
- 學術規範的專業表達
- 適當標註不確定性或限制
"""


@tool(
    description=TOOL_PROMPT,
)
async def self_rag_tool(
    query: str, state: Annotated[ChatbotState, InjectedState],
) -> str:
    container = ApplicationContainer()

    self_rag = container.self_rag()

    return await self_rag.run(query, state.get("thesis"))

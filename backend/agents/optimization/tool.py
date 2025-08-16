from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from containers import ApplicationContainer
from models.base import ChatbotState

TOOL_PROMPT = """學術論文優化工具

## 調用時機
- 用戶請求優化論文內容
- 需要改進論文的結構、語言表達或學術規範
- 要求提升論文的專業性和嚴謹性

## 功能特點
- 基於專業學術寫作規範進行優化
- 保持原有格式和結構完整性
- 改善語言表達和邏輯連貫性
- 確保學術誠信和內容準確性

## 注意事項
- 不會改變研究內容、數據或結論
- 嚴格保持 Markdown 和 LaTeX 格式
- 專注於表達優化而非內容創造
"""


@tool(
    description=TOOL_PROMPT,
)
@inject
async def optimize_thesis_tool(state: Annotated[ChatbotState, InjectedState]) -> str:
    container = ApplicationContainer()

    optimize_thesis = container.optimize_thesis(client_id=state.get("client_id"))

    return await optimize_thesis.ainvoke(state.get("thesis"))

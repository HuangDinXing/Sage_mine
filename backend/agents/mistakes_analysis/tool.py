#!/usr/bin/env python3

from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.base import ChatbotState


@tool(parse_docstring=True)
@inject
async def mistakes_analysis_tool(state: Annotated[ChatbotState, InjectedState]) -> str:
    """用於尋找論文錯誤的工具

    Args:
        state (ChatbotState): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        str: 論文的錯誤分析報告
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    thesis = state.get("thesis")
    assert thesis is not None, "Thesis is required in state"

    container = ApplicationContainer()

    mistakes_analyzer = container.mistakes_analyzer()

    return await mistakes_analyzer.ainvoke(thesis)

from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from agents import AgentState


@tool(parse_docstring=True)
@inject
async def mistakes_analysis_tool(state: Annotated[AgentState, InjectedState]) -> str:
    """呼叫錯誤分析Agent, 分析論文中的錯誤並產生報告。

    Args:
        state (AgentState): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        str: 論文的錯誤分析報告
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    thesis_id = state.get("thesis_id")

    container = ApplicationContainer()
    mistakes_analyzer = container.mistakes_analyzer()
    report_generator = container.report_generator()

    mistakes = await mistakes_analyzer.ainvoke(thesis_id)

    return report_generator.generate_report(mistakes)

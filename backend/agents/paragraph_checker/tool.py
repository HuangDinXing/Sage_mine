"""Tool for checking if a paragraph exists in the thesis."""

from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.base import ChatbotState


@tool(parse_docstring=True)
@inject
async def check_paragraph_tool(
    paragraph: str,
    state: Annotated[ChatbotState, InjectedState],
) -> bool:
    """檢查指定的段落是否存在於論文中。

    Args:
        paragraph (str): 要檢查的段落文字內容。
        state (ChatbotState): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        bool: True 表示段落存在於論文中, False 表示不存在。
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    thesis = state.get("thesis")
    assert thesis is not None, "Thesis is required in state"
    assert thesis.content is not None, "Thesis content is required"

    container = ApplicationContainer()
    paragraph_checker = container.paragraph_checker()

    return paragraph_checker.check_paragraph(
        paragraph=paragraph,
        thesis_content=thesis.content,
    )

"""Tool for reading images from thesis."""

from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.base import ChatbotState


@tool(parse_docstring=True)
@inject
async def read_image_tool(
    path_or_url: str,
    state: Annotated[ChatbotState, InjectedState],
) -> str:
    """讀取論文中的某個圖片。用於查看論文中的圖表和插圖內容。

    Args:
        path_or_url (str): 圖片的路徑或 URL。
        state (ChatbotState): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        str: Base64 編碼的圖片資料。
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    thesis = state.get("thesis")
    assert thesis is not None, "Thesis is required in state"

    container = ApplicationContainer()
    image_reader = container.image_reader()

    return await image_reader.get_image_by_path(path_or_url=path_or_url)

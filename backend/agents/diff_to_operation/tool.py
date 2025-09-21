from typing import Annotated

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.base import ChatbotState


@tool(parse_docstring=True)
@inject
async def diff_to_operation_tool(
    content: str,
    state: Annotated[ChatbotState, InjectedState],
) -> str:
    """用於修改論文內容的工具, 請確保有充足的上下文資訊, 以便建立正確的 Markdown diff。

    Args:
        content: Markdown diff 格式的修改內容, 用於指示論文應該如何修改。
        state (ChatbotState): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        str: 傳回原始的 content 字串, 表示已接收並處理該修改內容。
    """
    # Lazy import to avoid circular dependencies
    from containers import ApplicationContainer  # noqa: PLC0415

    client_id = state.get("client_id")
    assert client_id is not None, "Client ID is required in state"

    container = ApplicationContainer()

    diff_to_operation = container.diff_to_operation()

    result = await diff_to_operation.ainvoke(content)

    notification = container.notification()
    await notification.send_operations(
        client_id=client_id,
        operations=[result.model_dump()],
    )

    return content

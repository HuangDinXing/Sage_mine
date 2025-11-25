from pathlib import Path
from typing import Annotated, Any

from dependency_injector.wiring import inject
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.thesis.thesis import Thesis
from repositories.thesis_repository import ThesisRepository


@tool(parse_docstring=True)
@inject
async def read_thesis_style_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> dict[str, Any]:
    """讀取論文的段落樣式資訊, 適用於檢查論文格式是否符合規範。

    Args:
        state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        dict: 包含以下欄位的字典:
            - paragraphs (list[dict]): 文件中所有段落, 每個段落包含:
                - text (str): 段落文字預覽 (最多 20 字, 超過則截斷為 "...")
                - font_summary (list[str]): 段落中使用的字體名稱列表 (格式: "字體名稱 (字體大小pt)")
                - page_number (int): 段落所在的頁碼 (1-based)

    Raises:
        ValueError: 當 PDF 檔案不存在或無法讀取時
        RuntimeError: 當 PDF 解析失敗時
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    container = ApplicationContainer()
    database = container.database()
    async for session in database.get_session():
        repo = ThesisRepository(session)
        thesis = await repo.get_by_id(state.get("thesis_id"))

        if thesis is None:
            msg = f"Thesis with id {state.get('thesis_id')} not found"
            raise ValueError(msg)

        thesis = Thesis.model_validate(thesis)

        if thesis.pdf_path is None:
            msg = "Thesis PDF path is required for paragraph analysis"
            raise ValueError(msg)

    # Get absolute path to PDF file
    pdf_path = thesis.absolute_pdf_path
    if not pdf_path or not Path(pdf_path).exists():
        msg = f"PDF file not found: {thesis.pdf_path}"
        raise FileNotFoundError(msg)

    style_reader = container.style_reader()

    try:
        result = style_reader.read(pdf_path)
    except Exception as e:
        msg = f"Failed to read PDF: {e!s}"
        raise RuntimeError(msg) from e

    return result.model_dump()

from pathlib import Path
from typing import Annotated, Any

from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.thesis.thesis import Thesis
from repositories.thesis_repository import ThesisRepository


@tool(description="讀取論文的段落樣式資訊, 適用於檢查論文格式是否符合規範。")
async def read_thesis_style_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> dict[str, Any]:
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

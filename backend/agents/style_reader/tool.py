from pathlib import Path
from typing import Annotated, Any

from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.thesis.thesis import Thesis
from repositories.thesis_repository import ThesisRepository

from .cross_page_models import CrossPageAnalysisResult


async def _get_thesis_pdf_path(state: dict[str, Any]) -> str:
    """從 state 取得論文 PDF 的絕對路徑

    Args:
        state: 包含 thesis_id 的狀態字典

    Returns:
        PDF 檔案的絕對路徑

    Raises:
        ValueError: 當論文不存在或沒有 PDF 路徑時
        FileNotFoundError: 當 PDF 檔案不存在時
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
            msg = "Thesis PDF path is required for analysis"
            raise ValueError(msg)

    pdf_path = thesis.absolute_pdf_path
    if not pdf_path or not Path(pdf_path).exists():
        msg = f"PDF file not found: {thesis.pdf_path}"
        raise FileNotFoundError(msg)

    return pdf_path


@tool(description="讀取論文的段落樣式資訊, 適用於檢查論文格式是否符合規範。")
async def read_thesis_style_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> dict[str, Any]:
    from containers import ApplicationContainer  # noqa: PLC0415

    container = ApplicationContainer()
    pdf_path = await _get_thesis_pdf_path(state)

    style_reader = container.style_reader()

    try:
        result = style_reader.read(pdf_path)
    except Exception as e:
        msg = f"Failed to read PDF: {e!s}"
        raise RuntimeError(msg) from e

    return result.model_dump()


@tool(description="偵測論文 PDF 中的圖片是否有跨頁的情況, 適用於檢查圖片排版問題。")
async def detect_cross_page_images_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> dict[str, Any]:
    from containers import ApplicationContainer  # noqa: PLC0415

    container = ApplicationContainer()
    pdf_path = await _get_thesis_pdf_path(state)

    image_detector = container.image_cross_page_detector()

    try:
        cross_page_images, total_images = image_detector.detect(pdf_path)
    except Exception as e:
        msg = f"Failed to detect cross-page images: {e!s}"
        raise RuntimeError(msg) from e

    result = CrossPageAnalysisResult(
        cross_page_images=cross_page_images,
        total_images=total_images,
        cross_page_image_count=len(cross_page_images),
    )

    return result.model_dump()


@tool(description="偵測論文 PDF 中的表格是否有跨頁的情況, 適用於檢查表格排版問題。")
async def detect_cross_page_tables_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> dict[str, Any]:
    from containers import ApplicationContainer  # noqa: PLC0415

    container = ApplicationContainer()
    pdf_path = await _get_thesis_pdf_path(state)

    table_detector = container.table_cross_page_detector()

    try:
        cross_page_tables, total_tables = table_detector.detect(pdf_path)
    except Exception as e:
        msg = f"Failed to detect cross-page tables: {e!s}"
        raise RuntimeError(msg) from e

    result = CrossPageAnalysisResult(
        cross_page_tables=cross_page_tables,
        total_tables=total_tables,
        cross_page_table_count=len(cross_page_tables),
    )

    return result.model_dump()

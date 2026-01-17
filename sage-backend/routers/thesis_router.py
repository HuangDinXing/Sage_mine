import shutil
import tempfile
from pathlib import Path
from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from dependencies.auth import CurrentUser
from dependencies.database import get_db_session_dependency
from models.analysis_task import AnalysisTaskResult
from models.base import APIResponse
from models.thesis import (
    ThesisCreateRequest,
    ThesisFormatResponse,
    ThesisFormatUpdateRequest,
    ThesisResponse,
    ThesisUpdateRequest,
)
from services.api_key_service import APIKeyService
from services.thesis_analysis_service import ThesisAnalysisService
from services.thesis_pdf_service import ThesisPdfService
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
from utils.converter.docx_converter import DocxConverter
from utils.logging_config import get_logger

router = APIRouter(prefix="/theses", tags=["thesis"])
logger = get_logger(__name__)


@router.post("/", response_model=APIResponse[ThesisResponse], status_code=201)
@inject
async def create_thesis(
    thesis_data: ThesisCreateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
) -> APIResponse[ThesisResponse]:
    """Creates a new thesis."""
    try:
        thesis = await thesis_service.create_thesis(
            session,
            thesis_data,
            current_user.id,
        )
        return APIResponse.success(message="論文創建成功", data=thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.exception(
            "thesis_creation_failed", user_id=str(current_user.id), error=str(e),
        )
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/", response_model=APIResponse[list[ThesisResponse]])
@inject
async def get_theses(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
) -> APIResponse[list[ThesisResponse]]:
    """Retrieves all theses for the current user."""
    theses = await thesis_service.get_user_theses(session, current_user.id)
    return APIResponse.success(message="論文列表獲取成功", data=theses)


@router.get("/{thesis_id}/", response_model=APIResponse[ThesisResponse])
@inject
async def get_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
) -> APIResponse[ThesisResponse]:
    """Retrieves a specific thesis by ID for the current user."""
    thesis = await thesis_service.get_user_thesis_by_id(
        session,
        thesis_id,
        current_user.id,
    )
    if thesis is None:
        raise HTTPException(status_code=404, detail="Thesis not found")
    return APIResponse.success(message="論文獲取成功", data=thesis)


@router.put("/{thesis_id}/", response_model=APIResponse[ThesisResponse])
@inject
async def update_thesis(  # noqa: PLR0913
    thesis_id: UUID,
    thesis_data: ThesisUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
    api_key_service: Annotated[
        APIKeyService,
        Depends(Provide[ApplicationContainer.api_key_service]),
    ],
) -> APIResponse[ThesisResponse]:
    """Updates a thesis for the current user."""
    try:
        api_key = await api_key_service.get_api_key_for_user(session, current_user.id)

        updated_thesis = await thesis_service.update_user_thesis(
            session=session,
            thesis_id=thesis_id,
            thesis_data=thesis_data,
            user_id=current_user.id,
            api_key=api_key,
        )
        if updated_thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文更新成功", data=updated_thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.put("/{thesis_id}/format/", response_model=APIResponse[ThesisFormatResponse])
@inject
async def update_thesis_format(
    thesis_id: UUID,
    format_data: ThesisFormatUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
) -> APIResponse[ThesisFormatResponse]:
    """Updates format settings for a thesis."""
    updated_format = await thesis_service.update_user_thesis_format(
        session=session,
        thesis_id=thesis_id,
        format_data=format_data,
        user_id=current_user.id,
    )
    if updated_format is None:
        raise HTTPException(status_code=404, detail="Thesis not found")
    return APIResponse.success(message="論文格式設定更新成功", data=updated_format)


@router.delete("/{thesis_id}/", response_model=APIResponse[None], status_code=200)
@inject
async def delete_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
    api_key_service: Annotated[
        APIKeyService,
        Depends(Provide[ApplicationContainer.api_key_service]),
    ],
) -> APIResponse[None]:
    """Deletes a thesis for the current user."""
    # Fetch user's API key
    api_key = await api_key_service.get_api_key_for_user(session, current_user.id)

    deleted = await thesis_service.delete_user_thesis(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
        api_key=api_key,
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Thesis not found")
    return APIResponse.success(message="論文刪除成功")


@router.post("/{thesis_id}/generate-pdf/", response_model=APIResponse[ThesisResponse])
@inject
async def generate_thesis_pdf(
    thesis_id: UUID,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_pdf_service: Annotated[
        ThesisPdfService,
        Depends(Provide[ApplicationContainer.thesis_pdf_service]),
    ],
) -> APIResponse[ThesisResponse]:
    """生成論文的PDF檔案"""
    updated_thesis = await thesis_pdf_service.generate_pdf(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
    )
    return APIResponse.success(
        message="PDF生成成功",
        data=updated_thesis,
    )


@router.get("/{thesis_id}/download-docx/")
@inject
async def download_thesis_docx(
    thesis_id: UUID,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
    docx_converter: Annotated[
        DocxConverter,
        Depends(Provide[ApplicationContainer.docx_converter]),
    ],
) -> FileResponse:
    """下載論文的DOCX格式檔案"""
    # 檢查論文是否存在且屬於當前用戶
    thesis = await thesis_service.get_user_thesis_by_id(
        session,
        thesis_id,
        current_user.id,
    )
    if thesis is None:
        raise HTTPException(status_code=404, detail="Thesis not found")

    # 檢查論文是否有內容
    if not thesis.content:
        raise HTTPException(
            status_code=400,
            detail="論文內容為空,無法生成DOCX檔案",
        )

    try:
        path = await docx_converter.convert_to_docx_async(thesis)
        return FileResponse(path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成DOCX檔案失敗: {e!s}") from e


@router.post("/upload/", response_model=APIResponse[ThesisResponse], status_code=201)
@inject
async def upload_thesis_file(
    file: UploadFile,
    current_user: CurrentUser,
    background_tasks: BackgroundTasks,
    upload_thesis_service: Annotated[
        UploadThesisService,
        Depends(
            Provide[ApplicationContainer.upload_thesis_service],
        ),
    ],
) -> APIResponse[None]:
    # Save the uploaded file to a temporary location
    if not file.filename:
        raise HTTPException(status_code=400, detail="檔案名稱不能為空")
    sys_temp = Path(tempfile.gettempdir())
    file_path = sys_temp / file.filename
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    background_tasks.add_task(
        upload_thesis_service.upload,
        file_path,
        current_user.id,
    )

    return APIResponse.success(message="論文檔案上傳成功,正在背景處理內容提取")


# =============================================================================
# Analysis Endpoints (Thesis-based)
# =============================================================================


@router.post(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[AnalysisTaskResult],
    status_code=202,
)
@inject
async def trigger_thesis_analysis(  # noqa: PLR0913
    thesis_id: UUID,
    current_user: CurrentUser,
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_analysis_service: Annotated[
        ThesisAnalysisService,
        Depends(Provide[ApplicationContainer.thesis_analysis_service]),
    ],
    api_key_service: Annotated[
        APIKeyService,
        Depends(Provide[ApplicationContainer.api_key_service]),
    ],
) -> APIResponse[None]:
    # Validate user's API key before triggering analysis
    await api_key_service.validate_and_get_api_key(session, current_user.id)

    background_tasks.add_task(
        thesis_analysis_service.trigger_analysis,
        thesis_id=thesis_id,
        user_id=current_user.id,
    )

    return APIResponse.success(message="分析已觸發,正在背景執行")


@router.get(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[AnalysisTaskResult],
)
@inject
async def get_thesis_analysis_result(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_analysis_service: Annotated[
        ThesisAnalysisService,
        Depends(Provide[ApplicationContainer.thesis_analysis_service]),
    ],
) -> APIResponse[AnalysisTaskResult]:
    result = await thesis_analysis_service.get_thesis_analysis(
        thesis_id,
        current_user.id,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="論文不存在或尚未進行分析",
        )

    status_messages = {
        "pending": "分析待執行",
        "processing": "分析進行中",
        "completed": "分析完成",
        "failed": "分析失敗",
    }

    return APIResponse.success(
        message=status_messages.get(result.status, "未知狀態"),
        data=result,
    )


@router.delete(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[None],
    status_code=200,
)
@inject
async def delete_thesis_analysis_result(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_analysis_service: Annotated[
        ThesisAnalysisService,
        Depends(Provide[ApplicationContainer.thesis_analysis_service]),
    ],
) -> APIResponse[None]:
    deleted = await thesis_analysis_service.delete_thesis_analysis(
        thesis_id,
        current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="論文不存在或無分析結果",
        )

    return APIResponse.success(message="分析結果已刪除")

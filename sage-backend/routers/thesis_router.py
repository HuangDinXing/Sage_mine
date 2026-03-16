import asyncio
import shutil
import tempfile
from collections.abc import Generator
from pathlib import Path
from typing import Annotated
from urllib.parse import quote
from uuid import UUID, uuid4

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from dependencies.auth import CurrentUser
from dependencies.database import get_db_session_dependency
from models.analysis_task import AnalysisTaskResult
from models.base import APIResponse
from models.thesis import (
    ThesisCreateRequest,
    ThesisMetadataResponse,
    ThesisMetadataUpdateRequest,
    ThesisResponse,
    ThesisSettingsResponse,
    ThesisSettingsUpdateRequest,
    ThesisUpdateRequest,
)
from services.affiliation_service import AffiliationService
from services.export_service import ExportService
from services.thesis_analysis_service import ThesisAnalysisService
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
from utils.logging_config import get_logger

router = APIRouter(prefix="/theses", tags=["thesis"])
logger = get_logger(__name__)


def _iter_file_and_delete(path: str) -> Generator[bytes]:
    try:
        with Path(path).open("rb") as f:
            yield from f
    finally:
        Path(path).unlink(missing_ok=True)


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
            "thesis_creation_failed",
            user_id=str(current_user.id),
            error=str(e),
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
    return APIResponse.success(message="論文獲取成功", data=thesis)


@router.put("/{thesis_id}/", response_model=APIResponse[ThesisResponse])
@inject
async def update_thesis(
    thesis_id: UUID,
    thesis_data: ThesisUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
) -> APIResponse[ThesisResponse]:
    """Updates a thesis for the current user."""
    try:
        updated_thesis = await thesis_service.update_user_thesis(
            session=session,
            thesis_id=thesis_id,
            thesis_data=thesis_data,
            user_id=current_user.id,
        )
        if updated_thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文更新成功", data=updated_thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.put("/{thesis_id}/settings/", response_model=APIResponse[ThesisSettingsResponse])
@inject
async def update_thesis_settings(
    thesis_id: UUID,
    settings_data: ThesisSettingsUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
) -> APIResponse[ThesisSettingsResponse]:
    """Updates settings for a thesis."""
    updated = await thesis_service.update_user_thesis_settings(
        session=session,
        thesis_id=thesis_id,
        settings_data=settings_data,
        user_id=current_user.id,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Thesis not found")
    return APIResponse.success(message="論文設定更新成功", data=updated)


@router.put(
    "/{thesis_id}/metadata/",
    response_model=APIResponse[ThesisMetadataResponse],
)
@inject
async def update_thesis_metadata(
    thesis_id: UUID,
    metadata_data: ThesisMetadataUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    thesis_service: Annotated[
        ThesisService,
        Depends(Provide[ApplicationContainer.thesis_service]),
    ],
) -> APIResponse[ThesisMetadataResponse]:
    """Updates metadata for a thesis."""
    updated = await thesis_service.update_user_thesis_metadata(
        session=session,
        thesis_id=thesis_id,
        metadata_data=metadata_data,
        user_id=current_user.id,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Thesis not found")
    return APIResponse.success(message="論文元資料更新成功", data=updated)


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
) -> APIResponse[None]:
    """Deletes a thesis for the current user."""

    deleted = await thesis_service.delete_user_thesis(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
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
    export_service: Annotated[
        ExportService,
        Depends(Provide[ApplicationContainer.export_service]),
    ],
    affiliation_service: Annotated[
        AffiliationService,
        Depends(Provide[ApplicationContainer.affiliation_service]),
    ],
) -> APIResponse[ThesisResponse]:
    affiliation = await affiliation_service.get_affiliation(session, current_user.id)
    if affiliation is None:
        raise HTTPException(status_code=422, detail="請先設定所屬單位資訊")
    updated_thesis = await export_service.export_pdf(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
        affiliation=affiliation,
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
    export_service: Annotated[
        ExportService,
        Depends(Provide[ApplicationContainer.export_service]),
    ],
    affiliation_service: Annotated[
        AffiliationService,
        Depends(Provide[ApplicationContainer.affiliation_service]),
    ],
) -> StreamingResponse:
    affiliation = await affiliation_service.get_affiliation(session, current_user.id)
    if affiliation is None:
        raise HTTPException(status_code=422, detail="請先設定所屬單位資訊")
    path, thesis = await export_service.export_docx(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
        affiliation=affiliation,
    )

    filename = f"{thesis.title or thesis_id}.docx"

    encoded_filename = quote(filename)

    return StreamingResponse(
        _iter_file_and_delete(path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
        },
    )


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
    # Save the uploaded file to a unique temporary directory to avoid filename collisions
    if not file.filename:
        raise HTTPException(status_code=400, detail="檔案名稱不能為空")
    sys_temp = Path(tempfile.gettempdir())
    upload_dir = sys_temp / str(uuid4())
    upload_dir.mkdir()
    file_path = upload_dir / file.filename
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

_analysis_tasks: set[asyncio.Task[None]] = set()


def _on_analysis_done(task: asyncio.Task[None]) -> None:
    _analysis_tasks.discard(task)
    if not task.cancelled() and (exc := task.exception()):
        logger.exception("analysis_task_unhandled_error", error=str(exc))


@router.post(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[AnalysisTaskResult],
    status_code=202,
)
@inject
async def trigger_thesis_analysis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_analysis_service: Annotated[
        ThesisAnalysisService,
        Depends(Provide[ApplicationContainer.thesis_analysis_service]),
    ],
) -> APIResponse[None]:
    task = asyncio.create_task(
        thesis_analysis_service.trigger_analysis(
            thesis_id=thesis_id,
            user_id=current_user.id,
        ),
    )
    _analysis_tasks.add(task)
    task.add_done_callback(_on_analysis_done)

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

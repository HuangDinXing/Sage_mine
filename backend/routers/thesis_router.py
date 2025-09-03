import logging
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from db_config import get_db_session
from dependencies.auth import CurrentUser
from models.base import APIResponse
from models.thesis import Thesis as PydanticThesis
from models.thesis import ThesisCreate, ThesisFormat, ThesisFormatUpdate, ThesisUpdate
from services.thesis_pdf_service import ThesisPdfService
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
from utils.converter.docx_converter import DocxConverter

router = APIRouter(prefix="/theses", tags=["thesis"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=APIResponse[PydanticThesis], status_code=201)
@inject
async def create_thesis(
    thesis_data: ThesisCreate,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(
        Provide[ApplicationContainer.thesis_service],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Creates a new thesis."""
    try:
        thesis = await thesis_service.create_thesis(
            db_session,
            thesis_data,
            current_user.id,
        )
        return APIResponse.success(message="論文創建成功", data=thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"Error creating thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=APIResponse[list[PydanticThesis]])
@inject
async def get_theses(
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(
        Provide[ApplicationContainer.thesis_service],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Retrieves all theses for the current user."""
    try:
        theses = await thesis_service.get_user_theses(db_session, current_user.id)
        return APIResponse.success(message="論文列表獲取成功", data=theses)
    except Exception as e:
        print(f"Error getting theses: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{thesis_id}", response_model=APIResponse[PydanticThesis])
@inject
async def get_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(
        Provide[ApplicationContainer.thesis_service],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Retrieves a specific thesis by ID for the current user."""
    try:
        thesis = await thesis_service.get_user_thesis_by_id(
            thesis_id,
            current_user.id,
            db_session,
        )
        if thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文獲取成功", data=thesis)
    except HTTPException as http_exc:
        raise
    except Exception as e:
        print(f"Error getting thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{thesis_id}", response_model=APIResponse[PydanticThesis])
@inject
async def update_thesis(
    thesis_id: UUID,
    thesis_data: ThesisUpdate,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(
        Provide[ApplicationContainer.thesis_service],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Updates a thesis for the current user."""
    try:
        updated_thesis = await thesis_service.update_user_thesis(
            thesis_id,
            thesis_data,
            current_user.id,
            db_session,
        )
        if updated_thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文更新成功", data=updated_thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException as http_exc:
        raise
    except Exception as e:
        print(f"Error updating thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{thesis_id}/format", response_model=APIResponse[ThesisFormat])
@inject
async def update_thesis_format(
    thesis_id: UUID,
    format_data: ThesisFormatUpdate,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(
        Provide[ApplicationContainer.thesis_service],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Updates format settings for a thesis."""
    try:
        updated_format = await thesis_service.update_user_thesis_format(
            thesis_id,
            format_data.model_dump(),
            current_user.id,
            db_session,
        )
        if updated_format is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文格式設定更新成功", data=updated_format)
    except HTTPException as http_exc:
        raise
    except Exception as e:
        print(f"Error updating thesis format: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{thesis_id}", response_model=APIResponse[None], status_code=200)
@inject
async def delete_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(
        Provide[ApplicationContainer.thesis_service],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Deletes a thesis for the current user."""
    try:
        deleted = await thesis_service.delete_user_thesis(
            thesis_id,
            current_user.id,
            db_session,
        )
        if not deleted:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文刪除成功")
    except HTTPException as http_exc:
        raise
    except Exception as e:
        print(f"Error deleting thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{thesis_id}/generate-pdf", response_model=APIResponse[PydanticThesis])
@inject
async def generate_thesis_pdf(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_pdf_service: ThesisPdfService = Depends(
        Provide[ApplicationContainer.thesis_pdf_service],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """生成論文的PDF檔案"""
    try:
        updated_thesis = await thesis_pdf_service.generate_pdf(
            thesis_id=thesis_id,
            user_id=current_user.id,
            db_session=db_session,
        )

        return APIResponse.success(
            message="PDF生成成功",
            data=updated_thesis,
        )

    except HTTPException as http_exc:
        raise
    except Exception as e:
        print(f"Error generating thesis PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{thesis_id}/download-docx")
@inject
async def download_thesis_docx(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(
        Provide[ApplicationContainer.thesis_service],
    ),
    docx_converter: DocxConverter = Depends(
        Provide[ApplicationContainer.docx_converter],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """下載論文的DOCX格式檔案"""
    try:
        # 檢查論文是否存在且屬於當前用戶
        thesis = await thesis_service.get_user_thesis_by_id(
            thesis_id,
            current_user.id,
            db_session,
        )
        if thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")

        # 檢查論文是否有內容
        if not thesis.content:
            raise HTTPException(
                status_code=400,
                detail="論文內容為空，無法生成DOCX檔案",
            )

        try:
            path = docx_converter.convert_to_docx(thesis)

            return FileResponse(path)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"生成DOCX檔案失敗: {e!s}")

    except HTTPException as http_exc:
        print(f"Error downloading thesis DOCX: {http_exc.detail}")
        raise
    except Exception as e:
        print(f"Error downloading thesis DOCX: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload", response_model=APIResponse[PydanticThesis], status_code=201)
@inject
async def upload_thesis_file(
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    upload_thesis_service: UploadThesisService = Depends(
        Provide[ApplicationContainer.upload_thesis_service],
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    filename = (
        file.filename.rsplit(".", 1)[0] if "." in file.filename else file.filename
    )

    file_content = await file.read()
    await upload_thesis_service.validate_file(file, file_content)

    thesis = await upload_thesis_service.create_initial_thesis(
        filename,
        current_user.id,
        db_session,
    )

    background_tasks.add_task(
        upload_thesis_service.process_thesis_extraction,
        filename,
        file_content,
        current_user.id,
        thesis.id,
        db_session,
    )

    return APIResponse.success(
        message=f"論文檔案上傳成功，正在背景處理內容提取：{thesis.title}",
        data=thesis,
    )

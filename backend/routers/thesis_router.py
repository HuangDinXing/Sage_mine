import logging
from typing import List
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile,
)
from sqlalchemy.ext.asyncio import AsyncSession

from db_config import get_db_session
from dependencies.auth import CurrentUser
from models.base import APIResponse
from models.thesis import Thesis as PydanticThesis
from models.thesis import ThesisCreate, ThesisFormat, ThesisFormatUpdate, ThesisUpdate
from models.thesis.thesis import Thesis
from services.docx_converter import DocxConverter
from services.optimize_service import OptimizeService
from services.pdf_converter import PdfConverter
from services.thesis_pdf_service import ThesisPdfService
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService

router = APIRouter(prefix="/theses", tags=["thesis"])
logger = logging.getLogger(__name__)


async def get_thesis_service_from_state(request: Request) -> ThesisService:
    service = getattr(request.app.state, "thesis_service", None)
    if service is None:
        raise RuntimeError("ThesisService not initialized during application startup")
    return service


async def get_upload_thesis_service_from_state(
    request: Request,
) -> UploadThesisService:
    service = getattr(request.app.state, "upload_thesis_service", None)
    if service is None:
        raise RuntimeError(
            "UploadThesisService not initialized during application startup"
        )
    return service


def get_optimize_service(request: Request) -> OptimizeService:
    service = getattr(request.app.state, "optimize_service", None)

    if service is None:
        raise RuntimeError("OptimizeService not initialized during application startup")

    return service


def get_pdf_converter(request: Request) -> PdfConverter:
    service = getattr(request.app.state, "pdf_converter", None)

    if service is None:
        raise RuntimeError("PdfConverter not initialized during application startup")

    return service


def get_thesis_pdf_service(request: Request) -> ThesisPdfService:
    service = getattr(request.app.state, "thesis_pdf_service", None)

    if service is None:
        raise RuntimeError(
            "ThesisPdfService not initialized during application startup"
        )

    return service


@router.post("/", response_model=APIResponse[PydanticThesis], status_code=201)
async def create_thesis(
    thesis_data: ThesisCreate,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Creates a new thesis."""
    try:
        thesis = await thesis_service.create_thesis(
            db_session, thesis_data, current_user.id
        )
        return APIResponse.success(message="論文創建成功", data=thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"Error creating thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=APIResponse[List[PydanticThesis]])
async def get_theses(
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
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
async def get_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Retrieves a specific thesis by ID for the current user."""
    try:
        thesis = await thesis_service.get_user_thesis_by_id(
            thesis_id, current_user.id, db_session
        )
        if thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文獲取成功", data=thesis)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error getting thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{thesis_id}", response_model=APIResponse[PydanticThesis])
async def update_thesis(
    thesis_id: UUID,
    thesis_data: ThesisUpdate,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Updates a thesis for the current user."""
    try:
        updated_thesis = await thesis_service.update_user_thesis(
            thesis_id, thesis_data, current_user.id, db_session
        )
        if updated_thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文更新成功", data=updated_thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error updating thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{thesis_id}/format", response_model=APIResponse[ThesisFormat])
async def update_thesis_format(
    thesis_id: UUID,
    format_data: ThesisFormatUpdate,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Updates format settings for a thesis."""
    try:
        updated_format = await thesis_service.update_user_thesis_format(
            thesis_id, format_data.model_dump(), current_user.id, db_session
        )
        if updated_format is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文格式設定更新成功", data=updated_format)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error updating thesis format: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{thesis_id}", response_model=APIResponse[None], status_code=200)
async def delete_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Deletes a thesis for the current user."""
    try:
        deleted = await thesis_service.delete_user_thesis(
            thesis_id, current_user.id, db_session
        )
        if not deleted:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文刪除成功")
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error deleting thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{thesis_id}/optimize", response_model=APIResponse[str])
async def optimize_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    optimize_service=Depends(get_optimize_service),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Optimizes a thesis using AI for the current user."""
    try:
        optimized_content = await optimize_service.optimize_thesis(
            thesis_id, current_user.id, db_session
        )
        return APIResponse.success(message="論文優化完成", data=optimized_content)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error optimizing thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{thesis_id}/generate-pdf", response_model=APIResponse[PydanticThesis])
async def generate_thesis_pdf(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_pdf_service: ThesisPdfService = Depends(get_thesis_pdf_service),
    db_session: AsyncSession = Depends(get_db_session),
):
    """生成論文的PDF檔案"""
    try:
        updated_thesis = await thesis_pdf_service.generate_pdf(
            thesis_id=thesis_id,
            user_id=current_user.id,
            db_session=db_session,
            debug=True,
        )

        return APIResponse.success(
            message="PDF生成成功",
            data=updated_thesis,
        )

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error generating thesis PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{thesis_id}/download-docx")
async def download_thesis_docx(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """下載論文的DOCX格式檔案"""
    try:
        # 檢查論文是否存在且屬於當前用戶
        thesis = await thesis_service.get_user_thesis_by_id(
            thesis_id, current_user.id, db_session
        )
        if thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")

        # 檢查論文是否有內容
        if not thesis.content:
            raise HTTPException(
                status_code=400, detail="論文內容為空，無法生成DOCX檔案"
            )

        # 使用 DOCX 轉換器
        docx_converter = DocxConverter()

        try:
            # 轉換並獲取檔案內容和檔名
            file_content, filename = docx_converter.convert_to_docx(thesis, debug=True)

            # 處理中文檔名的 HTTP 響應頭編碼問題
            import urllib.parse

            # 使用 RFC 5987 格式處理國際化檔名，並提供備用 ASCII 檔名
            # 這樣可以避免 latin-1 編碼錯誤並保持更好的兼容性
            encoded_filename = urllib.parse.quote(filename)

            # 創建安全的 ASCII 備用檔名
            safe_filename = "thesis_output.docx"

            # 同時提供兩種格式以確保兼容性
            content_disposition = f"attachment; filename={safe_filename}; filename*=UTF-8''{encoded_filename}"

            # 返回檔案響應
            from fastapi.responses import Response

            return Response(
                content=file_content,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": content_disposition},
            )

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"生成DOCX檔案失敗: {str(e)}")

    except HTTPException as http_exc:
        print(f"Error downloading thesis DOCX: {http_exc.detail}")
        raise http_exc
    except Exception as e:
        print(f"Error downloading thesis DOCX: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload", response_model=APIResponse[PydanticThesis], status_code=201)
async def upload_thesis_file(
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    upload_thesis_service: UploadThesisService = Depends(
        get_upload_thesis_service_from_state
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    filename = (
        file.filename.rsplit(".", 1)[0] if "." in file.filename else file.filename
    )

    file_content = await file.read()
    await upload_thesis_service.validate_file(file, file_content)

    thesis = await upload_thesis_service.create_initial_thesis(
        filename, current_user.id, db_session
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
        message=f"論文檔案上傳成功，正在背景處理內容提取：{thesis.title}", data=thesis
    )

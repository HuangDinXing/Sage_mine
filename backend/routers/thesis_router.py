from io import BytesIO
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from markitdown import MarkItDown
from sqlalchemy.ext.asyncio import AsyncSession

from db_config import get_db_session
from dependencies.auth import CurrentUser
from models.base import APIResponse
from models.base import Thesis as PydanticThesis
from models.base import ThesisCreate, ThesisFormat, ThesisFormatUpdate, ThesisUpdate
from services.docx_converter import DocxConverter
from services.optimize_service import OptimizeService
from services.thesis_content_extractor import ThesisContentExtractorService
from services.thesis_service import ThesisService

router = APIRouter(prefix="/theses", tags=["thesis"])


async def get_thesis_service_from_state(request: Request) -> ThesisService:
    service = getattr(request.app.state, "thesis_service", None)
    if service is None:
        raise RuntimeError("ThesisService not initialized during application startup")
    return service


async def get_thesis_content_extractor_from_state(
    request: Request,
) -> ThesisContentExtractorService:
    service = getattr(request.app.state, "thesis_content_extractor", None)
    if service is None:
        raise RuntimeError(
            "ThesisContentExtractorService not initialized during application startup"
        )
    return service


def get_optimize_service(request: Request) -> OptimizeService:
    service = getattr(request.app.state, "optimize_service", None)

    if service is None:
        raise RuntimeError("OptimizeService not initialized during application startup")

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
    current_user: CurrentUser,
    file: UploadFile = File(...),
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    content_extractor: ThesisContentExtractorService = Depends(
        get_thesis_content_extractor_from_state
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """上傳論文檔案並建立新論文"""
    try:
        # 檢查檔案類型
        if not file.filename:
            raise HTTPException(status_code=400, detail="檔案名稱不能為空")

        # 檢查檔案副檔名
        file_extension = file.filename.lower().split(".")[-1]
        if file_extension not in ["pdf", "docx"]:
            raise HTTPException(
                status_code=400, detail="不支援的檔案格式，請上傳 PDF 或 DOCX 檔案"
            )

        # 檢查檔案大小 (限制為 10MB)
        content = await file.read()
        if len(content) > 10 * 1024 * 1024:  # 10MB
            raise HTTPException(status_code=400, detail="檔案大小不能超過 10MB")

        if len(content) == 0:
            raise HTTPException(status_code=400, detail="檔案內容為空")

        # 使用 markitdown 轉換檔案為 Markdown
        md = MarkItDown()
        file_stream = BytesIO(content)
        file_stream.name = file.filename  # 設定檔案名稱以便 markitdown 識別檔案類型

        # 轉換為 Markdown
        try:
            result = md.convert_stream(file_stream)
            # 分割成行
            lines = result.text_content.strip().split("\n")

            # 處理換行邏輯：保留空行作為段落分隔符，合併非空行
            processed_lines = []
            current_paragraph = []

            for line in lines:
                stripped_line = line.strip()

                if stripped_line == "":  # 空行，代表段落結束
                    if current_paragraph:  # 如果當前段落有內容
                        # 將當前段落的行合併為一行
                        processed_lines.append(" ".join(current_paragraph))
                        current_paragraph = []
                    processed_lines.append("")  # 保留空行作為段落分隔
                else:
                    current_paragraph.append(stripped_line)

            # 處理最後一個段落
            if current_paragraph:
                processed_lines.append(" ".join(current_paragraph))

            # 重新組合，保持段落結構
            markdown_content = "\n".join(processed_lines)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"檔案轉換失敗: {str(e)}")

        if not markdown_content or not markdown_content.strip():
            raise HTTPException(
                status_code=400, detail="轉換後的內容為空，請檢查檔案內容"
            )

        # 使用 LLM 提取論文結構化內容
        try:
            thesis_data = await content_extractor.extract_thesis_content(
                markdown_content=markdown_content, filename=file.filename
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"內容解析失敗: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"內容提取失敗: {str(e)}")

        # 建立新論文
        new_thesis = await thesis_service.create_thesis(
            db_session, thesis_data, current_user.id
        )

        return APIResponse.success(
            message=f"論文檔案上傳成功：{thesis_data.title}", data=new_thesis
        )

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error uploading thesis file: {e}")
        raise HTTPException(status_code=500, detail=f"檔案上傳失敗: {str(e)}")

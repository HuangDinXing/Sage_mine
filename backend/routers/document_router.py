from typing import List

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile,
)

from exceptions import DocumentNotFoundError, DocumentUploadError
from models.base import DocumentMetadata
from services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])


# 依賴注入
def get_document_service(request: Request):
    # Access the instance stored in app state during lifespan startup
    service = getattr(request.app.state, "document_service", None)

    if service is None:
        raise RuntimeError("RAGService not initialized during application startup")

    return service


@router.post("/")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    service: DocumentService = Depends(get_document_service),
):
    """上傳文件到系統"""
    try:
        content = await file.read()

        background_tasks.add_task(service.upload_document, content, file.filename)

        return {
            "message": "Document upload started in the background.",
            "filename": file.filename,
        }
    except DocumentUploadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[DocumentMetadata])
async def list_documents(service: DocumentService = Depends(get_document_service)):
    """列出所有已上傳的文件"""
    try:
        return await service.list_documents()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}")
async def delete_document(
    document_id: str, service: DocumentService = Depends(get_document_service)
):
    try:
        await service.delete_document(document_id)
        return {"message": f"Document {document_id} deleted"}
    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/")
async def delete_document(service: DocumentService = Depends(get_document_service)):
    try:
        await service.clear_documents()
        return {"message": f"Documents deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

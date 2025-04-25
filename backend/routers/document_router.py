from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from exceptions import DocumentNotFoundError, DocumentUploadError
from models.base import DocumentMetadata
from services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])


# 依賴注入
def get_document_service():
    return DocumentService()


@router.post("/", response_model=DocumentMetadata)
async def upload_document(
    file: UploadFile = File(...),
    service: DocumentService = Depends(get_document_service),
):
    """上傳文件到系統"""
    try:
        content = await file.read()
        doc = await service.upload_document(content, file.filename)
        return doc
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

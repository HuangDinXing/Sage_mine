from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile

from models import Query, Response
from services.rag_service import RAGService

router = APIRouter(prefix="/rag", tags=["rag"])


async def get_rag_service_from_state(request: Request):
    # Access the instance stored in app state during lifespan startup
    service = getattr(request.app.state, "rag_service", None)

    if service is None:
        raise RuntimeError("RAGService not initialized during application startup")

    return service


@router.post("/query", response_model=Response)
async def query_rag(
    text: Annotated[str, Form(...)],
    user_id: Annotated[str, Form(...)],
    file: Optional[UploadFile] = None,
    rag_service: RAGService = Depends(get_rag_service_from_state),
):
    """執行RAG查詢"""
    try:
        answer = await rag_service.query(
            query=Query(text=text, user_id=user_id, file=file)
        )

        response = Response(answer=answer)

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

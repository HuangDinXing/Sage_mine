from fastapi import APIRouter, Depends, HTTPException

from models import Query, Response
from services.rag_service import RAGService

router = APIRouter(prefix="/rag", tags=["rag"])


async def get_rag_service():
    return RAGService()


@router.post("/query", response_model=Response)
async def query_rag(
    query: Query,
    rag_service: RAGService = Depends(get_rag_service),
):
    """執行RAG查詢"""
    try:
        answer = await rag_service.query(question=query.text)

        response = Response(answer=answer)

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

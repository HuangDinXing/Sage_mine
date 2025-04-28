from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from db_config import get_db_session
from models.base import Conversation as PydanticConversation
from models.base import Response
from services.conversation_service import ConversationService
from services.rag_service import RAGService

router = APIRouter(prefix="/rag", tags=["rag"])


async def get_rag_service_from_state(request: Request) -> RAGService:
    service = getattr(request.app.state, "rag_service", None)
    if service is None:
        raise RuntimeError("RAGService not initialized during application startup")
    return service


async def get_conversation_service_from_state(request: Request) -> ConversationService:
    service = getattr(request.app.state, "conversation_service", None)
    if service is None:
        raise RuntimeError(
            "ConversationService not initialized during application startup"
        )
    return service


@router.post("/query", response_model=Response)
async def query_rag(
    text: Annotated[str, Form(...)],
    conversation_id: Annotated[Optional[UUID], Form()] = None,
    file: Optional[UploadFile] = None,
    rag_service: RAGService = Depends(get_rag_service_from_state),
    conversation_service: ConversationService = Depends(
        get_conversation_service_from_state
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """
    執行RAG查詢。如果未提供 conversation_id，則創建一個新的對話。
    """
    try:
        target_conversation_id: UUID
        conversation: PydanticConversation

        if not conversation_id:
            new_convo_pydantic = await conversation_service.create_conversation(
                db_session
            )
            target_conversation_id = new_convo_pydantic.id
            conversation = new_convo_pydantic
        else:
            target_conversation_id = conversation_id
            conversation = await conversation_service.get_conversation_by_id(
                target_conversation_id, db_session
            )
            if not conversation:
                raise HTTPException(
                    status_code=404,
                    detail=f"Conversation {target_conversation_id} not found",
                )

        answer = await rag_service.query(
            text=text,
            conversation_id=target_conversation_id,
            file=file,
        )

        return Response(answer=answer, conversation=conversation)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error during query: {e}")
        raise HTTPException(
            status_code=500, detail=f"An unexpected error occurred: {e}"
        )

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from db_config import get_db_session
from models.base import Conversation as PydanticConversation
from models.base import ConversationDetail as PydanticConversationDetail
from models.base import ConversationUpdate
from services.conversation_service import ConversationService
from services.rag_service import RAGService

from .rag_router import get_rag_service_from_state

router = APIRouter(prefix="/conversations", tags=["conversation"])


async def get_conversation_service_from_state(request: Request) -> ConversationService:
    service = getattr(request.app.state, "conversation_service", None)
    if service is None:
        raise RuntimeError(
            "ConversationService not initialized during application startup"
        )
    return service


@router.get("/", response_model=List[PydanticConversation])
async def get_conversations(
    conversation_service: ConversationService = Depends(
        get_conversation_service_from_state
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    try:
        conversations = await conversation_service.get_all_conversations(db_session)
        return conversations
    except Exception as e:
        print(f"Error getting conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{conversation_id}", response_model=PydanticConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    rag_service: RAGService = Depends(get_rag_service_from_state),
    conversation_service: ConversationService = Depends(
        get_conversation_service_from_state
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    try:
        conversation_meta = await conversation_service.get_conversation_by_id(
            conversation_id, db_session
        )
        if conversation_meta is None:
            raise HTTPException(
                status_code=404, detail="Conversation metadata not found"
            )

        messages = await rag_service.get_messages_from_checkpoint(
            conversation_id=conversation_id
        )

        return PydanticConversationDetail(
            id=conversation_meta.id,
            name=conversation_meta.name,
            created_at=conversation_meta.created_at,
            updated_at=conversation_meta.updated_at,
            messages=messages,
        )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error getting conversation details: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{conversation_id}", response_model=PydanticConversation)
async def update_conversation(
    conversation_id: UUID,
    update_data: ConversationUpdate,
    conversation_service: ConversationService = Depends(
        get_conversation_service_from_state
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    if update_data.name is None:
        raise HTTPException(
            status_code=400,
            detail="No update data provided (e.g., 'name' is required).",
        )
    try:
        updated_conversation = await conversation_service.update_conversation_name(
            conversation_id=conversation_id,
            name=update_data.name,
            db_session=db_session,
        )
        if updated_conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return updated_conversation
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error updating conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: UUID,
    rag_service: RAGService = Depends(get_rag_service_from_state),
    conversation_service: ConversationService = Depends(
        get_conversation_service_from_state
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    try:
        deleted_meta = await conversation_service.delete_conversation(
            conversation_id=conversation_id, db_session=db_session
        )
        if not deleted_meta:
            raise HTTPException(
                status_code=404, detail="Conversation not found in database"
            )

        await rag_service.delete_checkpoint_history(conversation_id)

        return None
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error deleting conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

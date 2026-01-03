from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from dependencies.database import get_db_session_dependency
from models.base import APIResponse
from models.base import Conversation as PydanticConversation
from models.base import Message as PydanticMessage
from services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversation"])


# Chat related models (kept for reference but chat endpoint removed)
class ChatRequest(BaseModel):
    message: str
    thesis_id: UUID


class ConversationCreateRequest(BaseModel):
    name: str | None = None
    thesis_id: UUID = Field(..., description="關聯的論文ID")


@router.post("/", response_model=APIResponse[PydanticConversation])
@inject
async def create_conversation(
    request: ConversationCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    conversation_service: Annotated[
        ConversationService, Depends(Provide[ApplicationContainer.conversation_service]),
    ],
) -> APIResponse[PydanticConversation]:
    """創建新的對話"""
    conversation = await conversation_service.create_conversation(
        thesis_id=request.thesis_id,
        session=session,
        name=request.name,
    )

    return APIResponse.success(message="對話創建成功", data=conversation)


@router.get(
    "/{conversation_id}/history/",
    response_model=APIResponse[list[PydanticMessage]],
)
@inject
async def get_conversation_history(
    conversation_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    conversation_service: Annotated[
        ConversationService, Depends(Provide[ApplicationContainer.conversation_service]),
    ],
) -> APIResponse[list[PydanticMessage]]:
    """獲取對話歷史記錄"""
    history = await conversation_service.get_conversation_history(
        conversation_id=conversation_id,
        session=session,
    )
    return APIResponse.success(message="對話歷史獲取成功", data=history)


@router.delete("/{conversation_id}/", response_model=APIResponse[None])
@inject
async def delete_conversation(
    conversation_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    conversation_service: Annotated[
        ConversationService, Depends(Provide[ApplicationContainer.conversation_service]),
    ],
) -> APIResponse[None]:
    """刪除對話及其歷史記錄"""
    success = await conversation_service.delete_conversation(
        conversation_id=conversation_id,
        session=session,
    )
    if not success:
        raise HTTPException(status_code=500, detail="刪除對話失敗")

    return APIResponse.success(message="對話歷史已清除")


@router.get(
    "/thesis/{thesis_id}/",
    response_model=APIResponse[list[PydanticConversation]],
)
@inject
async def get_conversations_by_thesis(
    thesis_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    conversation_service: Annotated[
        ConversationService, Depends(Provide[ApplicationContainer.conversation_service]),
    ],
) -> APIResponse[list[PydanticConversation]]:
    """取得特定論文的所有對話"""
    conversations = await conversation_service.get_conversations_by_thesis_id(
        thesis_id=thesis_id,
        session=session,
    )
    return APIResponse.success(message="對話列表取得成功", data=conversations)

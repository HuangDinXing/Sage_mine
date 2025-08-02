from typing import List, Optional
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from agents.agent import Chatbot
from containers import ApplicationContainer
from db_config import get_db_session
from models.base import APIResponse
from models.base import Conversation as PydanticConversation
from models.base import Message as PydanticMessage
from models.base import Response
from services.conversation_service import ConversationService
from services.thesis_service import ThesisService

router = APIRouter(prefix="/conversations", tags=["conversation"])


# Chat related models
class ChatRequest(BaseModel):
    message: str
    thesis_id: UUID


class ConversationCreateRequest(BaseModel):
    name: Optional[str] = None
    thesis_id: UUID = Field(..., description="關聯的論文ID")


@router.post("", response_model=APIResponse[PydanticConversation])
@inject
async def create_conversation(
    request: ConversationCreateRequest,
    conversation_service: ConversationService = Depends(
        Provide[ApplicationContainer.conversation_service]
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """創建新的對話"""
    conversation = await conversation_service.create_conversation(
        db_session=db_session, thesis_id=request.thesis_id, name=request.name
    )

    return APIResponse.success(message="對話創建成功", data=conversation)


@router.post("/{conversation_id}/chat", response_model=APIResponse[Response])
@inject
async def chat_with_agent(
    conversation_id: UUID,
    request: ChatRequest,
    chatbot_agent: Chatbot = Depends(Provide[ApplicationContainer.chatbot_agent]),
    conversation_service: ConversationService = Depends(
        Provide[ApplicationContainer.conversation_service]
    ),
    thesis_service: ThesisService = Depends(
        Provide[ApplicationContainer.thesis_service]
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    chat_response = await conversation_service.chat_with_agent(
        conversation_id=conversation_id,
        message=request.message,
        thesis_id=request.thesis_id,
        chatbot_agent=chatbot_agent,
        thesis_service=thesis_service,
        db_session=db_session,
    )
    return APIResponse.success(message="對話成功", data=chat_response)


@router.get(
    "/{conversation_id}/history", response_model=APIResponse[List[PydanticMessage]]
)
@inject
async def get_conversation_history(
    conversation_id: UUID,
    chatbot_agent: Chatbot = Depends(Provide[ApplicationContainer.chatbot_agent]),
    conversation_service: ConversationService = Depends(
        Provide[ApplicationContainer.conversation_service]
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    history = await conversation_service.get_conversation_history(
        conversation_id=conversation_id,
        chatbot_agent=chatbot_agent,
        db_session=db_session,
    )
    return APIResponse.success(message="對話歷史獲取成功", data=history)


@router.delete("/{conversation_id}", response_model=APIResponse[None])
@inject
async def delete_conversation(
    conversation_id: UUID,
    chatbot_agent: Chatbot = Depends(Provide[ApplicationContainer.chatbot_agent]),
    conversation_service: ConversationService = Depends(
        Provide[ApplicationContainer.conversation_service]
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    success = await conversation_service.clear_conversation_history(
        conversation_id=conversation_id,
        chatbot_agent=chatbot_agent,
        db_session=db_session,
    )
    if not success:
        raise HTTPException(status_code=500, detail="刪除對話失敗")

    return APIResponse.success(message="對話歷史已清除")


@router.get(
    "/thesis/{thesis_id}", response_model=APIResponse[List[PydanticConversation]]
)
@inject
async def get_conversations_by_thesis(
    thesis_id: UUID,
    conversation_service: ConversationService = Depends(
        Provide[ApplicationContainer.conversation_service]
    ),
    db_session: AsyncSession = Depends(get_db_session),
):
    """取得特定論文的所有對話"""
    conversations = await conversation_service.get_conversations_by_thesis_id(
        thesis_id=thesis_id, db_session=db_session
    )
    return APIResponse.success(message="對話列表取得成功", data=conversations)

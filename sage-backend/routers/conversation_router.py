from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from dependencies.auth import get_current_user
from dependencies.database import get_db_session_dependency
from models import (
    ConversationCreateRequest,
    ConversationResponse,
)
from models import (
    Message as PydanticMessage,
)
from models.base import APIResponse
from services.conversation_service import ConversationService

router = APIRouter(
    prefix="/conversations",
    tags=["conversation"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/", response_model=APIResponse[ConversationResponse])
@inject
async def create_conversation(
    request: ConversationCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    conversation_service: Annotated[
        ConversationService, Depends(Provide[ApplicationContainer.conversation_service]),
    ],
) -> APIResponse[ConversationResponse]:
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
    response_model=APIResponse[list[ConversationResponse]],
)
@inject
async def get_conversations_by_thesis(
    thesis_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    conversation_service: Annotated[
        ConversationService, Depends(Provide[ApplicationContainer.conversation_service]),
    ],
) -> APIResponse[list[ConversationResponse]]:
    """取得特定論文的所有對話"""
    conversations = await conversation_service.get_conversations_by_thesis_id(
        thesis_id=thesis_id,
        session=session,
    )
    return APIResponse.success(message="對話列表取得成功", data=conversations)

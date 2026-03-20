from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from dependencies.auth import get_current_user
from dependencies.services import ConversationServiceDep
from schemas import (
    ConversationCreateRequest,
    ConversationResponse,
)
from schemas import (
    Message as PydanticMessage,
)
from schemas.base import APIResponse

router = APIRouter(
    prefix="/conversations",
    tags=["conversation"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/", response_model=APIResponse[ConversationResponse])
async def create_conversation(
    request: ConversationCreateRequest,
    conversation_service: ConversationServiceDep,
) -> APIResponse[ConversationResponse]:
    conversation = await conversation_service.create_conversation(
        thesis_id=request.thesis_id,
        name=request.name,
    )

    return APIResponse.success(message="對話創建成功", data=conversation)


@router.get(
    "/{conversation_id}/history/",
    response_model=APIResponse[list[PydanticMessage]],
)
async def get_conversation_history(
    conversation_id: UUID,
    conversation_service: ConversationServiceDep,
) -> APIResponse[list[PydanticMessage]]:
    history = await conversation_service.get_conversation_history(
        conversation_id=conversation_id,
    )
    return APIResponse.success(message="對話歷史獲取成功", data=history)


@router.delete("/{conversation_id}/", response_model=APIResponse[None])
async def delete_conversation(
    conversation_id: UUID,
    conversation_service: ConversationServiceDep,
) -> APIResponse[None]:
    success = await conversation_service.delete_conversation(
        conversation_id=conversation_id,
    )
    if not success:
        raise HTTPException(status_code=500, detail="刪除對話失敗")

    return APIResponse.success(message="對話歷史已清除")


@router.get(
    "/thesis/{thesis_id}/",
    response_model=APIResponse[list[ConversationResponse]],
)
async def get_conversations_by_thesis(
    thesis_id: UUID,
    conversation_service: ConversationServiceDep,
) -> APIResponse[list[ConversationResponse]]:
    conversations = await conversation_service.get_conversations_by_thesis_id(
        thesis_id=thesis_id,
    )
    return APIResponse.success(message="對話列表取得成功", data=conversations)

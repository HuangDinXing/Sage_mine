import json
from collections.abc import AsyncGenerator
from typing import Annotated
from uuid import UUID, uuid4

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agents.chat.agent import Agent
from agents.common.checkpoint_manager import CheckpointManager
from agents.common.notification import STREAM_END, Notification, StreamEvent
from core.containers import ApplicationContainer
from core.uow import UnitOfWork
from db.database import Database
from dependencies.auth import CurrentUser
from schemas.agent import ChatRequestData
from services.conversation_service import ConversationService
from utils.background_tasks import BackgroundTaskSet

router = APIRouter(prefix="/agent", tags=["agent"])

_background_tasks = BackgroundTaskSet()


class ChatRequest(BaseModel):
    message: str
    conversation_id: UUID
    thesis_id: UUID


@inject
async def _execute_chat_task(
    request: ChatRequestData,
    notification: Notification = Provide[ApplicationContainer.notification],
    database: Database = Provide[ApplicationContainer.database],
    checkpoint_manager: CheckpointManager = Provide[
        ApplicationContainer.checkpoint_manager
    ],
    agent: Agent = Provide[ApplicationContainer.agent],
) -> None:
    try:
        async with database.get_session() as session:
            uow = UnitOfWork(session)
            conversation_service = ConversationService(
                uow=uow,
                checkpoint_manager=checkpoint_manager,
                agent=agent,
            )
            await conversation_service.chat(
                request=request,
            )
    finally:
        await notification.end_stream(request.client_id)


def _format_sse(event: StreamEvent) -> str:
    data = json.dumps(event.data, ensure_ascii=False)
    return f"event: {event.event}\ndata: {data}\n\n"


@router.post("/chat/")
@inject
async def chat(
    request: ChatRequest,
    user: CurrentUser,
    notification: Annotated[
        Notification,
        Depends(Provide[ApplicationContainer.notification]),
    ],
) -> StreamingResponse:
    """Start a chat task and stream agent events back via SSE."""
    client_id = uuid4()
    queue = notification.open_stream(client_id)

    _background_tasks.create(
        _execute_chat_task(
            ChatRequestData(
                message=request.message,
                conversation_id=request.conversation_id,
                thesis_id=request.thesis_id,
                user_id=user.id,
                client_id=client_id,
            ),
        ),
    )

    async def event_stream() -> AsyncGenerator[str]:
        try:
            while True:
                event = await queue.get()
                yield _format_sse(event)
                if event is STREAM_END:
                    break
        finally:
            notification.close_stream(client_id)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )

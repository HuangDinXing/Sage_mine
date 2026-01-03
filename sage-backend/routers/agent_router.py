
import asyncio
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from pydantic import BaseModel

from agents.common.task_manager import TaskManager, TaskStatus
from containers import ApplicationContainer
from db.database import Database
from exceptions.exceptions import TaskNotFoundError
from services.conversation_service import ConversationService
from websocket.context import RPCContext
from websocket.method_registry import MethodRegistry

container = ApplicationContainer()
method_registry: MethodRegistry = container.method_registry()

# hold references to background tasks to prevent them being garbage collected
_background_tasks: set[asyncio.Task[None]] = set()


class ChatRequest(BaseModel):
    message: str
    conversation_id: UUID
    thesis_id: UUID
    user_id: UUID
    client_id: UUID


class Response(BaseModel):
    success: bool
    message: str


@inject
async def _execute_chat_task(
    request: ChatRequest,
    conversation_service: ConversationService = Provide[
        ApplicationContainer.conversation_service
    ],
    task_manager: TaskManager = Provide[ApplicationContainer.task_manager],
    database: Database = Provide[ApplicationContainer.database],
) -> None:
    async with (
        task_manager.track_task(request.client_id),
        database.get_session() as session,
    ):
        await conversation_service.chat(
            conversation_id=request.conversation_id,
            client_id=request.client_id,
            message=request.message,
            thesis_id=request.thesis_id,
            user_id=request.user_id,
            session=session,
        )


@method_registry.register("agent.chat")
@inject
async def chat(
    message: str,
    conversation_id: UUID,
    thesis_id: UUID,
    context: RPCContext,
) -> Response:
    _task = asyncio.create_task(
        _execute_chat_task(
            ChatRequest(
                client_id=context.client_id,
                message=message,
                conversation_id=conversation_id,
                thesis_id=thesis_id,
                user_id=context.user_id,
            ),
        ),
    )
    _background_tasks.add(_task)
    _task.add_done_callback(lambda t: _background_tasks.discard(t))

    return Response(
        success=True,
        message="Chat task started",
    )


@method_registry.register("agent.get_task_status")
@inject
async def get_task_status(
    context: RPCContext,
    task_manager: TaskManager = Provide[ApplicationContainer.task_manager],
) -> TaskStatus:
    task = await task_manager.get_task(context.client_id)

    if not task:
        msg = f"Task not found for client_id={context.client_id}"
        raise TaskNotFoundError(msg)

    return task.status

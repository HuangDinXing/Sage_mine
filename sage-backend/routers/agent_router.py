from uuid import UUID

from dependency_injector.wiring import Provide, inject
from pydantic import BaseModel

from agents.agent import Agent
from agents.common.checkpoint_manager import CheckpointManager
from agents.common.task_manager import TaskManager, TaskStatus
from core.containers import ApplicationContainer
from core.uow import UnitOfWork
from db.database import Database
from exceptions.exceptions import TaskNotFoundError
from schemas.agent import ChatRequestData
from services.conversation_service import ConversationService
from utils.background_tasks import BackgroundTaskSet
from websocket.context import RPCContext
from websocket.method_registry import MethodRegistry

_background_tasks = BackgroundTaskSet()


class Response(BaseModel):
    success: bool
    message: str


@inject
async def _execute_chat_task(
    request: ChatRequestData,
    task_manager: TaskManager = Provide[ApplicationContainer.task_manager],
    database: Database = Provide[ApplicationContainer.database],
    checkpoint_manager: CheckpointManager = Provide[
        ApplicationContainer.checkpoint_manager
    ],
    agent: Agent = Provide[ApplicationContainer.agent],
) -> None:
    async with (
        task_manager.track_task(request.client_id),
        database.get_session() as session,
    ):
        uow = UnitOfWork(session)
        conversation_service = ConversationService(
            uow=uow,
            checkpoint_manager=checkpoint_manager,
            agent=agent,
        )
        await conversation_service.chat(
            request=request,
        )


@inject
async def chat(
    message: str,
    conversation_id: UUID,
    thesis_id: UUID,
    context: RPCContext,
) -> Response:
    _background_tasks.create(
        _execute_chat_task(
            ChatRequestData(
                message=message,
                conversation_id=conversation_id,
                thesis_id=thesis_id,
                user_id=context.user_id,
                client_id=context.client_id,
            ),
        ),
    )

    return Response(
        success=True,
        message="Chat task started",
    )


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


@inject
def register_agent_routes(
    method_registry: MethodRegistry = Provide[ApplicationContainer.method_registry],
) -> None:
    """Register agent RPC methods with the method registry."""
    method_registry.register("agent.chat")(chat)
    method_registry.register("agent.get_task_status")(get_task_status)

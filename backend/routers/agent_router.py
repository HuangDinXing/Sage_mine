import asyncio
from typing import Any

from dependency_injector.wiring import Provide, inject
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from agents.agent import Agent
from agents.common.task_manager import TaskManager, TaskStatus
from containers import ApplicationContainer
from db_config import async_engine
from services.conversation_service import ConversationService
from services.thesis_service import ThesisService

container = ApplicationContainer()
method_registry = container.method_registry()


class ChatRequest(BaseModel):
    message: str
    conversation_id: str
    thesis_id: str
    client_id: str | None = None


class Response(BaseModel):
    success: bool
    message: str


@inject
async def _execute_chat_task(
    request: ChatRequest,
    agent: Agent = Provide[ApplicationContainer.agent],
    conversation_service: ConversationService = Provide[
        ApplicationContainer.conversation_service
    ],
    thesis_service: ThesisService = Provide[ApplicationContainer.thesis_service],
    task_manager: TaskManager = Provide[ApplicationContainer.task_manager],
) -> None:
    try:
        task_manager.update_task_status(
            client_id=request.client_id,
            status=TaskStatus.RUNNING,
        )
        async with AsyncSession(async_engine) as db_session:
            await conversation_service.chat(
                conversation_id=request.conversation_id,
                client_id=request.client_id,
                message=request.message,
                thesis_id=request.thesis_id,
                agent=agent,
                thesis_service=thesis_service,
                db_session=db_session,
            )

        task_manager.update_task_status(
            client_id=request.client_id,
            status=TaskStatus.COMPLETED,
        )
    except Exception as e:
        print(f"Error in chat task: {e}")

        task_manager.update_task_status(
            client_id=request.client_id,
            status=TaskStatus.FAILED,
        )


@method_registry.register(
    "chat",
    description="Initiate async chat with the agent",
    response_model=Response,
    tags=["agent", "chat"],
    prefix="agent",
)
@inject
async def chat(
    message: str,
    conversation_id: str,
    thesis_id: str,
    context: dict | None = None,
    task_manager: TaskManager = Provide[ApplicationContainer.task_manager],
) -> dict[str, Any]:
    """Initiate async chat with the agent."""
    try:
        client_id = context.get("client_id") if context else None

        if not client_id:
            msg = "Missing client_id in context"
            raise Exception(msg)

        task_manager.create_task(client_id)

        asyncio.create_task(
            _execute_chat_task(
                ChatRequest(
                    client_id=client_id,
                    message=message,
                    conversation_id=conversation_id,
                    thesis_id=thesis_id,
                ),
            ),
        )

        return Response(
            success=True,
            message="Chat task has been started. You will receive a notification when completed.",
        )
    except Exception as e:
        return Response(
            success=False,
            message=str(e),
        )


@method_registry.register(
    "get_task_status",
    description="Get status of a task",
    response_model=TaskStatus,
    tags=["task"],
    prefix="agent",
)
@inject
async def get_task_status(
    context: dict | None = None,
    task_manager: TaskManager = Provide[ApplicationContainer.task_manager],
) -> dict[str, Any]:
    """Get task status."""

    client_id = context.get("client_id") if context else None

    if not client_id:
        msg = "Missing client_id in context"
        raise Exception(msg)

    task = task_manager.get_task(client_id)

    if not task:
        msg = "Task not found"
        raise Exception(msg)

    return task.status

import asyncio
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from utils.logging_config import get_logger

_COMPLETED_TASK_TTL = timedelta(minutes=10)

logger = get_logger(__name__)


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskAlreadyActiveError(Exception):
    """Raised when a client already has a pending or running task."""


class TaskNotFoundError(Exception):
    """Raised when a task for the given client id does not exist."""


class TaskInfo(BaseModel):
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TaskManager:
    """Lightweight in-memory task tracker."""

    def __init__(
        self,
        on_status_change: Callable[..., Any] | None = None,
    ):
        self._tasks: dict[UUID, TaskInfo] = {}
        self._lock = asyncio.Lock()
        self._on_status_change = on_status_change

    async def _create_task(self, client_id: UUID) -> TaskInfo:
        async with self._lock:
            self._purge_stale_tasks()

            current_task = self._tasks.get(client_id)
            if current_task and current_task.status in [
                TaskStatus.PENDING,
                TaskStatus.RUNNING,
            ]:
                msg = f"Client {client_id} already has an active task."
                raise TaskAlreadyActiveError(msg)

            task = TaskInfo()
            self._tasks[client_id] = task
            return task

    def _purge_stale_tasks(self) -> None:
        cutoff = datetime.now(UTC) - _COMPLETED_TASK_TTL
        terminal = {TaskStatus.COMPLETED, TaskStatus.FAILED}

        stale_ids = [
            cid
            for cid, task in self._tasks.items()
            if task.status in terminal and task.created_at < cutoff
        ]

        for cid in stale_ids:
            del self._tasks[cid]

    async def _update_task_status(
        self,
        client_id: UUID,
        status: TaskStatus,
    ) -> bool:
        async with self._lock:
            task = self._tasks.get(client_id)
            if not task:
                return False

            # Validate state transitions
            old_status = task.status
            allowed_transitions: dict[TaskStatus, set[TaskStatus]] = {
                TaskStatus.PENDING: {TaskStatus.RUNNING},
                TaskStatus.RUNNING: {TaskStatus.COMPLETED, TaskStatus.FAILED},
                TaskStatus.COMPLETED: set(),
                TaskStatus.FAILED: set(),
            }

            if status not in allowed_transitions.get(old_status, set()):
                logger.warning(
                    "task_illegal_state_transition",
                    client_id=str(client_id),
                    old_status=old_status.value,
                    new_status=status.value,
                )
                return False

            task.status = status

        # Invoke hook outside the lock to avoid deadlocks.
        if self._on_status_change:
            try:
                if asyncio.iscoroutinefunction(self._on_status_change):
                    await self._on_status_change(client_id, old_status, status, task)
                else:
                    self._on_status_change(client_id, old_status, status, task)
            except Exception:  # pragma: no cover - defensive logging
                logger.exception(
                    "task_status_change_hook_failed",
                    client_id=str(client_id),
                )

        logger.info(
            "task_status_changed",
            client_id=str(client_id),
            old_status=old_status.value,
            new_status=status.value,
        )

        return True

    async def get_task(self, client_id: UUID) -> TaskInfo | None:
        async with self._lock:
            return self._tasks.get(client_id)

    @asynccontextmanager
    async def track_task(self, client_id: UUID) -> AsyncGenerator[TaskInfo]:
        task = await self._create_task(client_id)
        await self._update_task_status(client_id, TaskStatus.RUNNING)
        try:
            yield task
            await self._update_task_status(client_id, TaskStatus.COMPLETED)
        except Exception:
            await self._update_task_status(client_id, TaskStatus.FAILED)
            raise

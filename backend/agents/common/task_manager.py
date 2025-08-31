import time
from enum import Enum

from pydantic import BaseModel, Field

from services.base_service import BaseService


class TaskStatus(str, Enum):
    """Task execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskInfo(BaseModel):
    """Task information for status tracking."""

    status: TaskStatus = Field(default=TaskStatus.PENDING)
    created_at: float = Field(default_factory=time.time)
    started_at: float | None = None
    completed_at: float | None = None


class TaskManager(BaseService):
    """Manages async task execution and status tracking."""

    def __init__(self):
        super().__init__()

        self._tasks: dict[str, TaskInfo] = {}

    def create_task(self, client_id: str) -> TaskInfo:
        """Create a new task."""

        current_task = self.get_task(client_id)

        if current_task and current_task.status in [
            TaskStatus.PENDING,
            TaskStatus.RUNNING,
        ]:
            msg = f"Client {client_id} already has an active task."
            raise Exception(msg)

        task = TaskInfo()

        self._tasks[client_id] = task

        return task

    def get_task(self, client_id: str) -> TaskInfo | None:
        """Get current task for client."""

        return self._tasks.get(client_id)

    def update_task_status(
        self,
        client_id: str,
        status: TaskStatus,
    ) -> bool:
        """Update task status."""

        task = self._tasks.get(client_id)

        if not task:
            return False

        task.status = status

        if status == TaskStatus.RUNNING and task.started_at is None:
            task.started_at = time.time()
        elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
            task.completed_at = time.time()

        return True

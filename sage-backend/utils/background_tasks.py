"""Utility for tracking fire-and-forget asyncio tasks to prevent garbage collection."""

import asyncio

from utils.logging_config import get_logger

logger = get_logger(__name__)


class BackgroundTaskSet:
    """Holds references to background asyncio tasks to prevent GC.

    Usage:
        tasks = BackgroundTaskSet()
        tasks.create(some_coroutine())
    """

    def __init__(self) -> None:
        self._tasks: set[asyncio.Task[None]] = set()

    def create(
        self, coro: asyncio.coroutines, *, name: str | None = None,
    ) -> asyncio.Task[None]:
        task = asyncio.create_task(coro, name=name)

        self._tasks.add(task)

        task.add_done_callback(self._on_done)

        return task

    def _on_done(self, task: asyncio.Task[None]) -> None:
        self._tasks.discard(task)

        if not task.cancelled() and (exc := task.exception()):
            logger.exception(
                "background_task_error",
                task_name=task.get_name(),
                error=str(exc),
            )

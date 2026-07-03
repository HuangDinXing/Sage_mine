"""Application lifecycle management (startup/shutdown)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import structlog

from agents.common.providers.factory import ModelFactory
from core.containers import ApplicationContainer
from core.uow import UnitOfWork
from exceptions.exceptions import DatabaseMigrationError
from schemas.review_task import ReviewTaskStatus, ReviewTaskUpdateData

logger = structlog.get_logger()

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable

    from fastapi import FastAPI

    from agents.common.checkpoint_manager import CheckpointManager
    from db.database import Database


class LifecycleManager:
    """
    Manages FastAPI application lifecycle events.

    Handles dependency injection container initialization,
    checkpoint manager setup, and graceful shutdown with error handling.
    """

    def __init__(self) -> None:
        """Initialize lifecycle manager."""
        self.container: ApplicationContainer | None = None

    async def startup(self, app: FastAPI) -> None:
        """
        Execute startup sequence.

        Args:
            app: FastAPI application instance
        """
        logger.info("app_startup_container_init_started")

        # Initialize DI container
        self.container = ApplicationContainer()
        app.container = self.container  # type: ignore[attr-defined]

        # Load chat model system defaults (timeouts, reasoning level,
        # rate limits, ...) from env-backed Config.
        ModelFactory.configure(self.container.config())

        # Run database migrations
        logger.info("app_startup_migration_started")
        database: Database = self.container.database()
        if not await database.migrate():
            error_msg = (
                "Database migration failed! "
                "Application cannot start without a migrated database. "
                "Check logs above for details."
            )
            logger.critical("app_startup_migration_failed", error=error_msg)
            raise DatabaseMigrationError(error_msg)
        logger.info("app_startup_migration_completed")

        # Setup CheckpointManager
        logger.info("app_startup_checkpoint_init_started")
        checkpoint_manager = self.container.checkpoint_manager()
        await checkpoint_manager.setup()
        logger.info("app_startup_checkpoint_init_completed")

        # Wire dependencies
        self.container.wire(
            packages=[
                "routers",
                "dependencies",
                "services",
                "agents",
                "utils",
            ],
            modules=[
                "main",
            ],
        )

        await self._mark_in_flight_as_paused()

        logger.info("app_startup_container_init_completed")

    async def _mark_in_flight_as_paused(self) -> None:
        """Mark any rows still in `processing` (crash victims) as `paused`.

        Why: the previous process died mid-run; users must explicitly resume
        via POST /analysis/ to avoid auto-restart loops on a poison thesis.
        """
        if not self.container:
            return

        database: Database = self.container.database()
        async with database.get_session() as session:
            uow = UnitOfWork(session)
            rows = await uow.review_tasks.list_by_status(ReviewTaskStatus.PROCESSING)
            for row in rows:
                await uow.review_tasks.update(
                    ReviewTaskUpdateData(
                        thesis_id=row.thesis_id,
                        status=ReviewTaskStatus.PAUSED,
                    ),
                )
                logger.info(
                    "startup_marked_paused",
                    thesis_id=str(row.thesis_id),
                    task_id=str(row.id),
                )

    async def shutdown(self) -> None:
        """Execute shutdown sequence with error collection."""
        logger.info("app_shutdown_started")

        if not self.container:
            logger.warning("app_shutdown_no_container")
            return

        errors: list[str] = []

        # Pause in-flight reviews BEFORE closing pools, so their cancel handlers
        # can still read checkpoint and write the DB row as PAUSED.
        try:
            review_task_runner = self.container.review_task_runner()
            if review_task_runner:
                await review_task_runner.shutdown()
        except Exception as e:
            error_msg = f"ReviewTaskRunner shutdown error: {e}"
            logger.exception("app_shutdown_review_runner_failed", error=str(e))
            errors.append(error_msg)

        # Cleanup CheckpointManager
        try:
            checkpoint_manager: CheckpointManager = self.container.checkpoint_manager()
            if checkpoint_manager:
                await checkpoint_manager.release()
                logger.info("app_shutdown_checkpoint_cleanup_completed")
        except Exception as e:
            error_msg = f"CheckpointManager cleanup error: {e}"
            logger.exception("app_shutdown_checkpoint_cleanup_failed", error=str(e))
            errors.append(error_msg)

        # Cleanup shared HTTP client
        try:
            http_client = self.container.http_client()
            await http_client.aclose()
            logger.info("app_shutdown_http_client_closed")
        except Exception as e:
            error_msg = f"HTTP client cleanup error: {e}"
            logger.exception("app_shutdown_http_client_close_failed", error=str(e))
            errors.append(error_msg)

        # Cleanup Database connections
        try:
            database: Database = self.container.database()
            if database and hasattr(database, "dispose"):
                await database.dispose()
                logger.info("app_shutdown_database_cleanup_completed")
        except Exception as e:
            error_msg = f"Database cleanup error: {e}"
            logger.exception("app_shutdown_database_cleanup_failed", error=str(e))
            errors.append(error_msg)

        if errors:
            logger.warning(
                "app_shutdown_completed_with_errors",
                error_count=len(errors),
            )
        else:
            logger.info("app_shutdown_completed_successfully")

        logger.info("app_shutdown_finished")

    @asynccontextmanager
    async def lifespan(self, app: FastAPI) -> AsyncGenerator[None]:
        """
        Lifespan context manager for FastAPI.

        Args:
            app: FastAPI application instance

        Yields:
            None during application runtime
        """
        await self.startup(app)
        yield
        await self.shutdown()


def create_lifespan_handler() -> Callable[[FastAPI], Any]:
    """
    Create a lifespan context manager for FastAPI.

    Returns:
        Async context manager function for FastAPI lifespan parameter
    """
    manager = LifecycleManager()
    return manager.lifespan

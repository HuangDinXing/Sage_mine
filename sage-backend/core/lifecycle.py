"""Application lifecycle management (startup/shutdown)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from containers import ApplicationContainer
from exceptions.exceptions import DatabaseMigrationError
from utils import logger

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
        logger.info("Initializing dependency injection container...")

        # Initialize DI container
        self.container = ApplicationContainer()
        app.container = self.container  # type: ignore[attr-defined]

        # Run database migrations
        logger.info("Starting database migration...")
        database: Database = self.container.database()
        if not await database.migrate():
            error_msg = (
                "Database migration failed! "
                "Application cannot start without a migrated database. "
                "Check logs above for details."
            )
            logger.critical(error_msg)
            raise DatabaseMigrationError(error_msg)
        logger.info("Database migration completed successfully.")

        # Setup CheckpointManager
        logger.info("Initializing CheckpointManager...")
        checkpoint_manager = self.container.checkpoint_manager()
        await checkpoint_manager.setup()
        logger.info("CheckpointManager initialized successfully.")

        # Wire dependencies
        self.container.wire(
            packages=[
                "routers",
                "dependencies",
                "services",
                "agents",
            ],
            modules=[
                "main",
            ],
        )

        logger.info("Dependency injection container initialized successfully.")

    async def shutdown(self) -> None:
        """Execute shutdown sequence with error collection."""
        logger.info("Shutting down...")

        if not self.container:
            logger.warning("No container to shutdown")
            return

        errors: list[str] = []

        # Cleanup CheckpointManager
        try:
            checkpoint_manager: CheckpointManager = self.container.checkpoint_manager()
            if checkpoint_manager:
                await checkpoint_manager.release()
                logger.info("CheckpointManager cleanup completed.")
        except Exception as e:
            error_msg = f"CheckpointManager cleanup error: {e}"
            logger.error(error_msg)
            errors.append(error_msg)

        # Cleanup Database connections
        try:
            database: Database = self.container.database()
            if database and hasattr(database, "dispose"):
                await database.dispose()
                logger.info("Database cleanup completed.")
        except Exception as e:
            error_msg = f"Database cleanup error: {e}"
            logger.error(error_msg)
            errors.append(error_msg)

        if errors:
            logger.warning("Shutdown completed with errors: %s", "; ".join(errors))
        else:
            logger.info("Container shutdown completed successfully.")

        logger.info("Shutdown completed.")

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

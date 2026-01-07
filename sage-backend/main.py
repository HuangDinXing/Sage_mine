import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from fastapi import FastAPI
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles

from containers import ApplicationContainer
from exceptions import (
    general_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from middleware.logging_middleware import RequestLoggingMiddleware
from middleware.rate_limit import setup_rate_limiting
from middleware.security import SecurityHeadersMiddleware
from routers import (
    auth_router,
    conversation_router,
    health_router,
    image_router,
    system_router,
    thesis_router,
    user_config_router,
)
from utils import logger
from utils.config import Config

if TYPE_CHECKING:
    from agents.common.checkpoint_manager import CheckpointManager
    from db.database import Database


class APIApplication:
    def __init__(  # noqa: PLR0913
        self,
        title: str = "Sage API Service",
        description: str = "A REST API service for Sage",
        version: str = "1.0.0",
        api_prefix: str = "/api",
        cors_origins: list[str] | None = None,
        static_files_directory: str = "/app/files",
    ):
        self.title = title
        self.description = description
        self.version = version
        self.api_prefix = api_prefix
        self.cors_origins = cors_origins or ["*"]
        self.static_files_directory = static_files_directory

        self.container: ApplicationContainer | None = None
        self.app = self._create_app()

        self._setup_exception_handlers()
        self._setup_middleware()
        self._setup_routers()
        self._setup_static_files()

    def _create_app(self) -> FastAPI:
        return FastAPI(
            title=self.title,
            description=self.description,
            version=self.version,
            lifespan=self._lifespan,
            redirect_slashes=False,
        )

    @asynccontextmanager
    async def _lifespan(self, _app: FastAPI) -> AsyncGenerator[None]:
        await self._startup()
        yield
        await self._shutdown()

    async def _startup(self) -> None:
        logger.info("Initializing dependency injection container...")

        self.container = ApplicationContainer()
        self.app.container = self.container  # type: ignore[attr-defined]

        logger.info("Initializing CheckpointManager...")
        checkpoint_manager = self.container.checkpoint_manager()
        await checkpoint_manager.setup()
        logger.info("CheckpointManager initialized successfully.")

        self.container.wire(
            packages=[
                "routers",
                "dependencies",
                "services",
                "agents",
            ],
            modules=[
                __name__,
            ],
        )

        logger.info("Dependency injection container initialized successfully.")

    async def _shutdown(self) -> None:
        logger.info("Shutting down...")

        if self.container:
            errors = []

            # Cleanup CheckpointManager
            try:
                checkpoint_manager: CheckpointManager = (
                    self.container.checkpoint_manager()
                )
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

    def _setup_exception_handlers(self) -> None:
        handlers: list[tuple[type[Exception], Any]] = [
            (HTTPException, http_exception_handler),
            (RequestValidationError, validation_exception_handler),
            (Exception, general_exception_handler),
        ]
        for exception_type, handler in handlers:
            self.app.add_exception_handler(exception_type, handler)

    def _setup_middleware(self) -> None:
        config = Config()

        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=self.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        if config.trusted_hosts != ["*"]:
            self.app.add_middleware(
                TrustedHostMiddleware,
                allowed_hosts=config.trusted_hosts,
            )

        self.app.add_middleware(SecurityHeadersMiddleware)
        self.app.add_middleware(RequestLoggingMiddleware)

        setup_rate_limiting(self.app)

    def _setup_routers(self) -> None:
        # Health check router (mounted at root, no prefix)
        self.app.include_router(health_router.router)

        # API routers (with prefix)
        api_routers = [
            conversation_router,
            thesis_router,
            auth_router,
            image_router,
            system_router,
            user_config_router,
        ]
        for router in api_routers:
            self.app.include_router(router.router, prefix=self.api_prefix)

    def _setup_static_files(self) -> None:
        self.app.mount(
            f"{self.api_prefix}/files",
            StaticFiles(directory=self.static_files_directory),
            name="files",
        )

    def get_app(self) -> FastAPI:
        return self.app


# Create app instance for testing and deployment
api_app = APIApplication()
app = api_app.get_app()


if __name__ == "__main__":
    import asyncio

    import uvicorn

    # Run migrations before starting the server
    async def run_migrations() -> bool:
        from containers import ApplicationContainer  # noqa: PLC0415

        container = ApplicationContainer()
        database = container.database()
        logger.info("Running pre-startup database migrations...")
        if not await database.migrate():
            logger.error("Database migration failed!")
            return False
        logger.info("Database migrations completed successfully.")
        await database.dispose()
        return True

    if not asyncio.run(run_migrations()):
        sys.exit(1)

    # Ensure logging is properly configured before starting uvicorn
    from utils.logger import setup_logging

    setup_logging()

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        proxy_headers=True,
        access_log=False,
    )

import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from containers import ApplicationContainer
from exceptions import (
    general_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from routers import (
    auth_router,
    conversation_router,
    image_router,
    system_router,
    thesis_router,
    user_config_router,
)
from utils import logger


class APIApplication:
    """FastAPI application class providing better encapsulation and configuration management."""

    def __init__(  # noqa: PLR0913
        self,
        title: str = "Ask My Thesis API Service",
        description: str = "A REST API service for Ask My Thesis",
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
        """Create FastAPI application instance."""
        return FastAPI(
            title=self.title,
            description=self.description,
            version=self.version,
            lifespan=self._lifespan,
            redirect_slashes=False,
        )

    @asynccontextmanager
    async def _lifespan(self, _app: FastAPI) -> AsyncGenerator[None]:
        """Application lifecycle management."""
        await self._startup()
        yield
        await self._shutdown()

    async def _startup(self) -> None:
        """Application startup logic."""
        logger.info("Initializing dependency injection container...")

        self.container = ApplicationContainer()
        self.app.container = self.container  # type: ignore[attr-defined]

        logger.info("Initializing CheckpointManager...")
        checkpoint_manager = self.container.checkpoint_manager()
        await checkpoint_manager.setup()
        logger.info("CheckpointManager initialized successfully.")

        self.container.wire(
            modules=[
                "routers.thesis_router",
                "routers.conversation_router",
                "routers.auth_router",
                "routers.image_router",
                "routers.agent_router",
                "routers.system_router",
                "routers.user_config_router",
                __name__,
            ],
        )

        self._register_rpc_methods()

        logger.info("Dependency injection container initialized successfully.")

    async def _shutdown(self) -> None:
        """Application shutdown logic."""
        logger.info("Shutting down...")

        if self.container:
            try:
                await self.container.shutdown()
                logger.info("Container shutdown completed successfully.")
            except Exception as e:
                logger.error("Error during container shutdown: %s", str(e))

        logger.info("Shutdown completed.")

    def _register_rpc_methods(self) -> None:
        """Register all RPC method modules."""
        try:
            import routers.agent_router  # noqa: PLC0415

            logger.info("All RPC methods registered successfully.")
        except Exception:
            logger.exception("Error registering RPC methods")

    def _setup_exception_handlers(self) -> None:
        """Setup exception handlers."""
        handlers: list[tuple[type[Exception], Any]] = [
            (HTTPException, http_exception_handler),
            (RequestValidationError, validation_exception_handler),
            (Exception, general_exception_handler),
        ]
        for exception_type, handler in handlers:
            self.app.add_exception_handler(exception_type, handler)

    def _setup_middleware(self) -> None:
        """Setup middleware."""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=self.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    def _setup_routers(self) -> None:
        """Setup routers."""
        routers = [
            conversation_router,
            thesis_router,
            auth_router,
            image_router,
            system_router,
            user_config_router,
        ]
        for router in routers:
            self.app.include_router(router.router, prefix=self.api_prefix)

    def _setup_static_files(self) -> None:
        """Setup static file serving."""
        self.app.mount(
            f"{self.api_prefix}/files",
            StaticFiles(directory=self.static_files_directory),
            name="files",
        )

    def get_app(self) -> FastAPI:
        """Get FastAPI application instance."""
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

    # Configure uvicorn to use our logging setup
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        proxy_headers=True,
        log_level="info",
    )

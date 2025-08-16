import asyncio
import logging
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from containers import ApplicationContainer
from db_config import cleanup_database_connections, run_alembic_migrations


class APIApplication:
    """FastAPI application class providing better encapsulation and configuration management."""

    def __init__(
        self,
        title: str = "Ask My Thesis API Service",
        description: str = "A REST API service for Ask My Thesis",
        version: str = "1.0.0",
        api_prefix: str = "/api",
        cors_origins: Optional[List[str]] = None,
        static_files_directory: str = "/app/files",
    ):
        self.title = title
        self.description = description
        self.version = version
        self.api_prefix = api_prefix
        self.cors_origins = cors_origins or ["*"]
        self.static_files_directory = static_files_directory

        self.logger = logging.getLogger("uvicorn")
        self.container: Optional[ApplicationContainer] = None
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
        )

    @asynccontextmanager
    async def _lifespan(self, app: FastAPI):
        """Application lifecycle management."""
        await self._startup()
        yield
        await self._shutdown()

    async def _startup(self):
        """Application startup logic."""
        self.logger.info("Running database migrations...")
        if not run_alembic_migrations():
            self.logger.error(
                "Database migration failed! Application may not work correctly."
            )
        else:
            self.logger.info("Database migrations completed successfully.")

        self.logger.info("Initializing dependency injection container...")

        self.container = ApplicationContainer()
        self.app.container = self.container
        self.container.wire(
            modules=[
                "routers.thesis_router",
                "routers.conversation_router",
                "routers.auth_router",
                "routers.image_router",
                "routers.agent_router",
                "routers.system_router",
                __name__,
            ]
        )

        self._register_rpc_methods()

        self.logger.info("Dependency injection container initialized successfully.")

    async def _shutdown(self):
        """Application shutdown logic."""
        self.logger.info("Shutting down...")

        if self.container:
            try:
                chatbot_agent = self.container.chatbot_agent()
                if hasattr(chatbot_agent, "close_pool"):
                    self.logger.info("Closing ChatbotAgent connection pool...")
                    await chatbot_agent.close_pool()
            except Exception as e:
                self.logger.error(f"Error closing ChatbotAgent connection pool: {e}")

        try:
            await asyncio.sleep(0.1)
        except Exception as e:
            self.logger.error(f"Error during shutdown delay: {e}")

        if not await cleanup_database_connections():
            self.logger.warning("Warning: Database cleanup encountered errors.")

        self.logger.info("Shutdown completed.")

    def _register_rpc_methods(self):
        """Register all RPC method modules."""
        try:
            import routers.agent_router

            self.logger.info("All RPC methods registered successfully.")
        except Exception as e:
            self.logger.error(f"Error registering RPC methods: {e}")

    def _setup_exception_handlers(self):
        """Setup exception handlers."""

        from exceptions import (
            general_exception_handler,
            http_exception_handler,
            validation_exception_handler,
        )

        handlers = [
            (HTTPException, http_exception_handler),
            (RequestValidationError, validation_exception_handler),
            (Exception, general_exception_handler),
        ]
        for exception_type, handler in handlers:
            self.app.add_exception_handler(exception_type, handler)

    def _setup_middleware(self):
        """Setup middleware."""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=self.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    def _setup_routers(self):
        """Setup routers."""

        from routers import (
            auth_router,
            conversation_router,
            image_router,
            system_router,
            thesis_router,
        )

        routers = [
            conversation_router,
            thesis_router,
            auth_router,
            image_router,
            system_router,
        ]
        for router in routers:
            self.app.include_router(router.router, prefix=self.api_prefix)

    def _setup_static_files(self):
        """Setup static file serving."""
        self.app.mount(
            f"{self.api_prefix}/files",
            StaticFiles(directory=self.static_files_directory),
            name="files",
        )

    def get_app(self) -> FastAPI:
        """Get FastAPI application instance."""
        return self.app


if __name__ == "__main__":
    import uvicorn

    api_app = APIApplication()
    app = api_app.get_app()

    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="debug")

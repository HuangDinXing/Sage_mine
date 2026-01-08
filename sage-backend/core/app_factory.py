"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from utils.config import Config

from .config import AppConfig
from .exception_handlers import setup_exception_handlers
from .lifecycle import create_lifespan_handler
from .middleware import setup_middleware
from .routers import setup_routers


def create_app(
    app_config: AppConfig | None = None,
    env_config: Config | None = None,
) -> FastAPI:
    """
    Factory function to create configured FastAPI application.

    This is the main entry point for creating the application with all
    components properly configured and wired together.

    Args:
        app_config: Application configuration (uses defaults if None)
        env_config: Environment configuration (creates new if None)

    Returns:
        Configured FastAPI application instance

    Example:
        >>> app = create_app()
        >>> # With custom config:
        >>> custom_config = AppConfig(api_prefix="/v1")
        >>> app = create_app(app_config=custom_config)
    """
    # Initialize configurations
    if app_config is None:
        app_config = AppConfig()

    if env_config is None:
        env_config = Config()

    # Create FastAPI app with lifespan
    app = FastAPI(
        title=app_config.app_title,
        description=app_config.app_description,
        version=app_config.app_version,
        lifespan=create_lifespan_handler(),
        redirect_slashes=app_config.redirect_slashes,
    )

    # Setup components in order
    setup_exception_handlers(app)
    setup_middleware(app, app_config, env_config)
    setup_routers(app, app_config)

    # Mount static files
    app.mount(
        app_config.static_files_path,
        StaticFiles(directory=app_config.static_files_directory),
        name=app_config.static_files_name,
    )

    return app

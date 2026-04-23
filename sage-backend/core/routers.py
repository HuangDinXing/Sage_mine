"""Router registry and setup."""

from __future__ import annotations

from typing import TYPE_CHECKING

from routers import (
    auth_router,
    conversation_router,
    export_router,
    health_router,
    image_router,
    models_router,
    review_router,
    system_router,
    thesis_router,
    user_affiliation_router,
    user_config_router,
)

if TYPE_CHECKING:
    from fastapi import APIRouter, FastAPI

    from core.config import AppConfig


class RouterRegistry:
    """
    Registry for FastAPI routers.

    Manages router registration with proper prefix handling.
    Separates routers that need API prefix from those that don't.
    """

    def __init__(self, app_config: AppConfig) -> None:
        """
        Initialize router registry.

        Args:
            app_config: Application configuration
        """
        self.app_config = app_config
        self._root_routers: list[APIRouter] = []
        self._api_routers: list[APIRouter] = []

        # Register default routers
        self._register_defaults()

    def _register_defaults(self) -> None:
        """Register default application routers."""
        self._api_routers.extend(
            [
                health_router.router,
                conversation_router.router,
                thesis_router.router,
                export_router.router,
                review_router.router,
                auth_router.router,
                image_router.router,
                system_router.router,
                user_config_router.router,
                user_affiliation_router.router,
                models_router.router,
            ],
        )

    def add_root_router(self, router: APIRouter) -> None:
        """
        Add a router to be mounted at root (no prefix).

        Args:
            router: FastAPI router instance
        """
        self._root_routers.append(router)

    def add_api_router(self, router: APIRouter) -> None:
        """
        Add a router to be mounted with API prefix.

        Args:
            router: FastAPI router instance
        """
        self._api_routers.append(router)

    def setup(self, app: FastAPI) -> None:
        """
        Apply all registered routers to the FastAPI app.

        Args:
            app: FastAPI application instance
        """
        # Include root routers (no prefix)
        for router in self._root_routers:
            router.redirect_slashes = True
            app.include_router(router)

        # Include API routers (with prefix)
        for router in self._api_routers:
            router.redirect_slashes = True
            app.include_router(router, prefix=self.app_config.api_prefix)

    def get_routers(self) -> dict[str, list[APIRouter]]:
        """
        Get all registered routers.

        Returns:
            Dictionary with 'root' and 'api' router lists
        """
        return {
            "root": self._root_routers.copy(),
            "api": self._api_routers.copy(),
        }


def setup_routers(app: FastAPI, app_config: AppConfig) -> None:
    """
    Convenience function to setup default routers.

    Args:
        app: FastAPI application instance
        app_config: Application configuration
    """
    registry = RouterRegistry(app_config)
    registry.setup(app)

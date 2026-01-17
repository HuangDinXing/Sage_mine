"""Middleware registry and setup."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from middleware import (
    RequestLoggingMiddleware,
    SecurityHeadersMiddleware,
    setup_rate_limiting,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi import FastAPI
    from starlette.types import ASGIApp

    from core.config import AppConfig
    from utils.config import Config


class MiddlewareRegistry:
    """
    Registry for FastAPI middleware.

    Manages middleware registration order and configuration.
    Middleware is applied in reverse order of registration (LIFO).
    """

    def __init__(self, app_config: AppConfig, env_config: Config) -> None:
        """
        Initialize middleware registry.

        Args:
            app_config: Application configuration
            env_config: Environment configuration
        """
        self.app_config = app_config
        self.env_config = env_config
        self._middleware: list[
            tuple[type[Any] | Callable[[ASGIApp], ASGIApp], dict[str, Any]]
        ] = []
        self._custom_setup: list[Callable[[FastAPI], None]] = []

        # Register default middleware in desired order
        self._register_defaults()

    def _register_defaults(self) -> None:
        """Register default middleware stack."""
        # 1. CORS Middleware
        self._middleware.append(
            (
                CORSMiddleware,
                {
                    "allow_origins": self.app_config.cors_origins,
                    "allow_credentials": self.app_config.cors_credentials,
                    "allow_methods": self.app_config.cors_methods,
                    "allow_headers": self.app_config.cors_headers,
                },
            ),
        )

        # 2. Trusted Host Middleware (conditional)
        if self.env_config.trusted_hosts != ["*"]:
            self._middleware.append(
                (
                    TrustedHostMiddleware,
                    {"allowed_hosts": self.env_config.trusted_hosts},
                ),
            )

        # 3. Security Headers Middleware
        self._middleware.append((SecurityHeadersMiddleware, {}))

        # 4. Request Logging Middleware
        self._middleware.append((RequestLoggingMiddleware, {}))

        # 5. Rate Limiting (custom setup)
        self._custom_setup.append(
            lambda app: setup_rate_limiting(
                app,
                default_limit=self.app_config.rate_limit_default,
            ),
        )

    def add_middleware(
        self,
        middleware_class: type[Any] | Callable[[ASGIApp], ASGIApp],
        **options: Any,
    ) -> None:
        """
        Add custom middleware to the stack.

        Args:
            middleware_class: Middleware class or callable
            **options: Middleware configuration options
        """
        self._middleware.append((middleware_class, options))

    def add_custom_setup(self, setup_func: Callable[[FastAPI], None]) -> None:
        """
        Add custom middleware setup function.

        Args:
            setup_func: Function that takes FastAPI app and sets up middleware
        """
        self._custom_setup.append(setup_func)

    def setup(self, app: FastAPI) -> None:
        """
        Apply all registered middleware to the FastAPI app.

        Args:
            app: FastAPI application instance
        """
        # Apply standard middleware
        for middleware_class, options in self._middleware:
            app.add_middleware(middleware_class, **options)  # type: ignore[arg-type]

        # Apply custom setup functions
        for setup_func in self._custom_setup:
            setup_func(app)


def setup_middleware(app: FastAPI, app_config: AppConfig, env_config: Config) -> None:
    """
    Convenience function to setup default middleware.

    Args:
        app: FastAPI application instance
        app_config: Application configuration
        env_config: Environment configuration
    """
    registry = MiddlewareRegistry(app_config, env_config)
    registry.setup(app)

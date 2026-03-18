"""Exception handler registry and setup."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException, RequestValidationError
from starlette.responses import Response

from exceptions import (
    app_exception_handler,
    conflict_error_handler,
    general_exception_handler,
    http_exception_handler,
    not_found_error_handler,
    permission_denied_error_handler,
    validation_error_handler,
    validation_exception_handler,
)
from exceptions.exceptions import (
    AppError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)

ExceptionHandler = Callable[[Request, Exception], Awaitable[Response]]


class ExceptionHandlerRegistry:
    """
    Registry for FastAPI exception handlers.

    Provides a centralized, testable way to manage exception handlers
    with clear registration order and type safety.
    """

    def __init__(self) -> None:
        """Initialize the registry with default handlers."""
        self._handlers: list[tuple[type[Exception], ExceptionHandler]] = [
            (HTTPException, cast("ExceptionHandler", http_exception_handler)),
            (
                RequestValidationError,
                cast("ExceptionHandler", validation_exception_handler),
            ),
            (NotFoundError, cast("ExceptionHandler", not_found_error_handler)),
            (
                PermissionDeniedError,
                cast("ExceptionHandler", permission_denied_error_handler),
            ),
            (ConflictError, cast("ExceptionHandler", conflict_error_handler)),
            (ValidationError, cast("ExceptionHandler", validation_error_handler)),
            (AppError, cast("ExceptionHandler", app_exception_handler)),
            (Exception, cast("ExceptionHandler", general_exception_handler)),
        ]

    def register(
        self,
        exception_type: type[Exception],
        handler: ExceptionHandler,
    ) -> None:
        """
        Register a custom exception handler.

        Args:
            exception_type: Exception class to handle
            handler: Handler function
        """
        self._handlers.append((exception_type, handler))

    def setup(self, app: FastAPI) -> None:
        """
        Apply all registered exception handlers to the FastAPI app.

        Args:
            app: FastAPI application instance
        """
        for exception_type, handler in self._handlers:
            app.add_exception_handler(exception_type, handler)

    def get_handlers(self) -> list[tuple[type[Exception], Any]]:
        """
        Get all registered handlers.

        Returns:
            List of (exception_type, handler) tuples
        """
        return self._handlers.copy()


def setup_exception_handlers(app: FastAPI) -> None:
    """
    Convenience function to setup default exception handlers.

    Args:
        app: FastAPI application instance
    """
    registry = ExceptionHandlerRegistry()
    registry.setup(app)

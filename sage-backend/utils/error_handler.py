"""
Common error handling decorator for converting exceptions to user-friendly messages.

This module provides a flexible decorator that can handle both sync and async functions,
automatically detecting the function type and applying appropriate error handling.
"""

import asyncio
import functools
from collections.abc import Callable, Coroutine
from typing import Any, ParamSpec, TypeVar, cast

from utils.logging_config import get_logger

logger = get_logger(__name__)

P = ParamSpec("P")
T = TypeVar("T")


def handle_errors(
    error_mappings: dict[type[Exception], str] | None = None,
    *,
    default_message: str = "發生未預期的錯誤",
) -> (
    Callable[[Callable[P, T]], Callable[P, T]]
    | Callable[
        [Callable[P, Coroutine[Any, Any, T]]],
        Callable[P, Coroutine[Any, Any, T]],
    ]
):
    """
    Decorator to handle exceptions and convert them to user-friendly error messages.

    This decorator automatically detects whether the decorated function is async or sync
    and applies the appropriate error handling. When an exception occurs, it logs the
    technical details and raises a RuntimeError with a user-friendly message.

    Args:
        error_mappings: Dictionary mapping exception types to user-friendly error messages.
            The decorator will check exception types in definition order, so place more
            specific exceptions before general ones.
        default_message: Default message for exceptions not in the mappings.

    Returns:
        Decorated function with error handling applied.

    Raises:
        RuntimeError: With user-friendly message when an exception occurs.

    Example:
        @handle_errors({
            FileNotFoundError: "找不到指定的檔案",
            PermissionError: "沒有權限存取檔案",
            ValueError: "輸入值不正確",
        })
        async def process_file(path: str):
            ...

        @handle_errors({
            httpx.TimeoutException: "請求逾時",
            httpx.HTTPStatusError: "HTTP 請求失敗",
        })
        async def fetch_data(url: str):
            ...
    """

    def decorator(
        func: Callable[P, T] | Callable[P, Coroutine[Any, Any, T]],
    ) -> Callable[P, T] | Callable[P, Coroutine[Any, Any, T]]:
        # Use empty dict if no mappings provided
        mappings = error_mappings or {}

        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            # Type narrowing: validate that func returns a Coroutine before entering try block
            result = func(*args, **kwargs)
            if not isinstance(result, Coroutine):
                msg = "Expected coroutine but got non-awaitable result"
                raise TypeError(msg)

            try:
                return await result
            except Exception as e:
                error_message = _get_error_message(e, mappings, default_message)
                logger.warning(
                    "error_handler_caught_exception",
                    function=func.__qualname__,
                    exception_type=type(e).__name__,
                    error=str(e),
                )
                raise RuntimeError(error_message) from e

        @functools.wraps(func)
        def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            try:
                result = func(*args, **kwargs)
            except Exception as e:
                error_message = _get_error_message(e, mappings, default_message)
                logger.warning(
                    "error_handler_caught_exception",
                    function=func.__qualname__,
                    exception_type=type(e).__name__,
                    error=str(e),
                )
                raise RuntimeError(error_message) from e

            # Type narrowing: validate that result is not a Coroutine after try block
            if isinstance(result, Coroutine):
                msg = "Expected non-coroutine but got awaitable result"
                raise TypeError(msg)
            return result

        # Automatically detect if function is async
        if asyncio.iscoroutinefunction(func):
            return cast(
                "Callable[P, T] | Callable[P, Coroutine[Any, Any, T]]",
                async_wrapper,
            )
        return cast(
            "Callable[P, T] | Callable[P, Coroutine[Any, Any, T]]",
            sync_wrapper,
        )

    return cast(
        "Callable[[Callable[P, T]], Callable[P, T]] | Callable[[Callable[P, Coroutine[Any, Any, T]]], Callable[P, Coroutine[Any, Any, T]]]",
        decorator,
    )


def _get_error_message(
    exception: Exception,
    mappings: dict[type[Exception], str],
    default: str,
) -> str:
    """
    Get the user-friendly error message for an exception based on mappings.

    Args:
        exception: The exception instance.
        mappings: Dictionary of exception type to message mappings.
        default: Default message if no mapping found.

    Returns:
        User-friendly error message string.
    """
    for exc_type, message in mappings.items():
        if isinstance(exception, exc_type):
            return message
    return default

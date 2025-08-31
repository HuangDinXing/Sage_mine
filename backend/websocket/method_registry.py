"""
Global Method Registry for JSON-RPC 2.0.

This module provides a global singleton registry system for registering and calling
RPC methods dynamically with FastAPI-style routing capabilities.
Uses dependency-injector's standard wiring mechanism.
"""

import asyncio
import inspect
from collections.abc import Callable
from functools import wraps
from typing import Any, get_type_hints

from pydantic import BaseModel, ValidationError

from services.base_service import BaseService

from .exceptions import InvalidJSONRPCException, JSONRPCError, MethodNotFoundException


class RPCMethodInfo:
    """Enhanced information about an RPC method."""

    def __init__(
        self,
        name: str,
        func: Callable,
        description: str | None = None,
        tags: list[str] | None = None,
        response_model: type[BaseModel] | None = None,
        params_schema: dict[str, Any] | None = None,
    ):
        self.name = name
        self.func = func
        self.description = description
        self.tags = tags or []
        self.response_model = response_model
        self.params_schema = params_schema
        self.signature = inspect.signature(func)
        self.type_hints = get_type_hints(func)
        self.is_async = asyncio.iscoroutinefunction(func)


class MethodRegistry(BaseService):
    """
    Global singleton registry for JSON-RPC methods with dependency-injector integration.

    Provides method registration, validation, invocation, and FastAPI-style
    decorators with support for prefixes, tags, and Pydantic validation.
    Uses dependency-injector's wiring mechanism for dependency injection.
    """

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize Global Method Registry (singleton)."""
        if self._initialized:
            return

        super().__init__()
        self._methods: dict[str, Callable] = {}
        self._method_info: dict[str, RPCMethodInfo] = {}
        self._initialized = True

    def register(
        self,
        name: str | None = None,
        description: str | None = None,
        params_schema: dict[str, Any] | None = None,
        tags: list[str] | None = None,
        response_model: type[BaseModel] | None = None,
        include_context: bool = True,
        prefix: str = "",
    ):
        """
        Decorator to register a method with enhanced FastAPI-style features.

        Args:
            name: Method name (defaults to function name, will be prefixed if prefix is provided)
            description: Method description for documentation
            params_schema: JSON schema for parameter validation
            tags: Tags for categorization
            response_model: Pydantic model for response validation
            include_context: Whether to inject WebSocket context as parameter
            prefix: Method name prefix (e.g., "agent" -> "agent.methodname")
        """

        def decorator(func: Callable):
            method_name = name or func.__name__
            full_name = f"{prefix}.{method_name}" if prefix else method_name

            if full_name.startswith("rpc."):
                msg = f"Method name '{full_name}' is reserved (starts with 'rpc.')"
                raise ValueError(
                    msg,
                )

            method_info = RPCMethodInfo(
                name=full_name,
                func=func,
                description=description or func.__doc__,
                tags=tags or [],
                response_model=response_model,
                params_schema=params_schema,
            )

            @wraps(func)
            async def wrapper(*args, **kwargs):
                try:
                    context = None
                    if include_context and "context" in kwargs:
                        context = kwargs.pop("context")

                    if context and "context" in method_info.signature.parameters:
                        kwargs["context"] = context

                    if method_info.is_async:
                        result = await func(*args, **kwargs)
                    else:
                        result = func(*args, **kwargs)

                    if response_model and result is not None:
                        try:
                            if isinstance(result, dict):
                                result = response_model(**result).model_dump()
                            elif not isinstance(result, response_model):
                                if hasattr(result, "__dict__"):
                                    result = response_model(
                                        **result.__dict__,
                                    ).model_dump()
                        except ValidationError as e:
                            self.logger.exception(
                                f"Response validation error in {full_name}: {e}",
                            )
                            msg = f"Response validation failed: {e}"
                            raise InvalidJSONRPCException(
                                msg,
                                code=JSONRPCError.INTERNAL_ERROR,
                            )

                    return result

                except ValidationError as e:
                    self.logger.exception(
                        f"Parameter validation error in {full_name}: {e}",
                    )
                    msg = f"Parameter validation failed: {e}"
                    raise InvalidJSONRPCException(
                        msg,
                        code=JSONRPCError.INVALID_PARAMS,
                    )
                except Exception as e:
                    self.logger.exception(f"Error in RPC method {full_name}: {e}")
                    raise

            self._methods[full_name] = wrapper
            self._method_info[full_name] = method_info

            self.logger.info(
                f"Registered RPC method: {full_name} with tags: {tags or []}",
            )
            return func

        return decorator

    def has_method(self, name: str) -> bool:
        """Check if method is registered."""
        return name in self._methods

    async def call_method(
        self,
        name: str,
        params: list[Any] | dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> Any:
        """
        Call a registered method.

        Args:
            name: Method name
            params: Method parameters (positional or named)
            context: Additional context (e.g., WebSocket, user info)

        Returns:
            Method result

        Raises:
            MethodNotFoundException: If method is not registered
            InvalidJSONRPCException: If parameters are invalid
        """
        if not self.has_method(name):
            msg = f"Method '{name}' not found"
            raise MethodNotFoundException(
                msg,
                code=JSONRPCError.METHOD_NOT_FOUND,
            )

        method = self._methods[name]
        method_info = self._method_info[name]
        signature = method_info.signature

        try:
            if params is None:
                args, kwargs = [], {}
            elif isinstance(params, list):
                args, kwargs = params, {}
            elif isinstance(params, dict):
                args, kwargs = [], params
            else:
                msg = "Parameters must be an array or object"
                raise InvalidJSONRPCException(
                    msg,
                    code=JSONRPCError.INVALID_PARAMS,
                )

            if context and "context" in signature.parameters:
                kwargs["context"] = context

            if method_info.is_async:
                result = await method(*args, **kwargs)
            else:
                result = method(*args, **kwargs)

            return result

        except TypeError as e:
            msg = f"Invalid parameters: {e!s}"
            raise InvalidJSONRPCException(
                msg,
                code=JSONRPCError.INVALID_PARAMS,
            )
        except Exception as e:
            msg = f"Method execution failed: {e!s}"
            raise InvalidJSONRPCException(
                msg,
                code=JSONRPCError.INTERNAL_ERROR,
                data={"exception": str(e), "type": type(e).__name__},
            )

"""
Method Registry for JSON-RPC 2.0.

This module provides a registry system for registering and calling
RPC methods dynamically.
"""

import asyncio
import inspect
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Union

from .exceptions import InvalidJSONRPCException, JSONRPCError, MethodNotFoundException


class MethodRegistry:
    """
    Registry for JSON-RPC methods.

    Provides method registration, validation, and invocation
    with support for both sync and async methods.
    """

    def __init__(self):
        self._methods: Dict[str, Callable] = {}
        self._method_info: Dict[str, Dict[str, Any]] = {}

    def register(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
        params_schema: Optional[Dict[str, Any]] = None,
    ):
        """
        Decorator to register a method.

        Args:
            name: Method name (defaults to function name)
            description: Method description for documentation
            params_schema: JSON schema for parameter validation
        """

        def decorator(func: Callable):
            method_name = name or func.__name__

            # Validate method name
            if method_name.startswith("rpc."):
                raise ValueError(
                    f"Method name '{method_name}' is reserved (starts with 'rpc.')"
                )

            # Store method and metadata
            self._methods[method_name] = func
            self._method_info[method_name] = {
                "description": description,
                "params_schema": params_schema,
                "is_async": asyncio.iscoroutinefunction(func),
                "signature": inspect.signature(func),
            }

            @wraps(func)
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)

            return wrapper

        return decorator

    def register_method(
        self,
        name: str,
        func: Callable,
        description: Optional[str] = None,
        params_schema: Optional[Dict[str, Any]] = None,
    ):
        """
        Register a method directly.

        Args:
            name: Method name
            func: Function to register
            description: Method description
            params_schema: JSON schema for parameter validation
        """
        if name.startswith("rpc."):
            raise ValueError(f"Method name '{name}' is reserved (starts with 'rpc.')")

        self._methods[name] = func
        self._method_info[name] = {
            "description": description,
            "params_schema": params_schema,
            "is_async": asyncio.iscoroutinefunction(func),
            "signature": inspect.signature(func),
        }

    def unregister(self, name: str) -> bool:
        """
        Unregister a method.

        Args:
            name: Method name to unregister

        Returns:
            True if method was found and removed, False otherwise
        """
        if name in self._methods:
            del self._methods[name]
            del self._method_info[name]
            return True
        return False

    def has_method(self, name: str) -> bool:
        """Check if method is registered."""
        return name in self._methods

    def get_method_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get method information."""
        return self._method_info.get(name)

    def list_methods(self) -> List[str]:
        """List all registered method names."""
        return list(self._methods.keys())

    def get_methods_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all registered methods."""
        return self._method_info.copy()

    async def call_method(
        self,
        name: str,
        params: Optional[Union[List[Any], Dict[str, Any]]] = None,
        context: Optional[Dict[str, Any]] = None,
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
            raise MethodNotFoundException(
                f"Method '{name}' not found", code=JSONRPCError.METHOD_NOT_FOUND
            )

        method = self._methods[name]
        method_info = self._method_info[name]
        signature = method_info["signature"]

        try:
            # Prepare arguments
            if params is None:
                args, kwargs = [], {}
            elif isinstance(params, list):
                args, kwargs = params, {}
            elif isinstance(params, dict):
                args, kwargs = [], params
            else:
                raise InvalidJSONRPCException(
                    "Parameters must be an array or object",
                    code=JSONRPCError.INVALID_PARAMS,
                )

            # Add context if method expects it and context is provided
            if context and "context" in signature.parameters:
                kwargs["context"] = context

            # Call method (async or sync)
            if method_info["is_async"]:
                result = await method(*args, **kwargs)
            else:
                result = method(*args, **kwargs)

            return result

        except TypeError as e:
            # Parameter mismatch
            raise InvalidJSONRPCException(
                f"Invalid parameters: {str(e)}", code=JSONRPCError.INVALID_PARAMS
            )
        except Exception as e:
            # Method execution error
            raise InvalidJSONRPCException(
                f"Method execution failed: {str(e)}",
                code=JSONRPCError.INTERNAL_ERROR,
                data={"exception": str(e), "type": type(e).__name__},
            )


# Global method registry instance
default_registry = MethodRegistry()


# Convenience decorator using the default registry
def rpc_method(
    name: Optional[str] = None,
    description: Optional[str] = None,
    params_schema: Optional[Dict[str, Any]] = None,
):
    """Convenience decorator for registering methods to the default registry."""
    return default_registry.register(name, description, params_schema)

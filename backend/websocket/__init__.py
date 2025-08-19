"""
WebSocket JSON-RPC 2.0 Implementation for FastAPI.

This module provides a complete JSON-RPC 2.0 implementation over WebSocket,
including connection management, method registry, dependency injection, and protocol handling.
"""

from .connection_manager import ConnectionManager

# Import order is important due to dependencies
from .exceptions import JSONRPCError, WebSocketRPCException
from .jsonrpc import JSONRPCHandler, JSONRPCRequest, JSONRPCResponse
from .method_registry import MethodRegistry

__all__ = [
    "ConnectionManager",
    "JSONRPCHandler",
    "JSONRPCRequest",
    "JSONRPCResponse",
    "MethodRegistry",
    "JSONRPCError",
    "WebSocketRPCException",
]

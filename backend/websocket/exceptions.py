"""
WebSocket specific exceptions for JSON-RPC 2.0 implementation.
"""

from typing import Any, Dict, Optional


class WebSocketRPCException(Exception):
    """Base exception for WebSocket RPC operations."""

    def __init__(
        self, message: str, code: Optional[int] = None, data: Optional[Any] = None
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.data = data


class JSONRPCError:
    """JSON-RPC 2.0 error codes and messages according to specification."""

    # Standard JSON-RPC 2.0 error codes
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603

    # Server error range: -32000 to -32099
    SERVER_ERROR_MIN = -32099
    SERVER_ERROR_MAX = -32000

    ERROR_MESSAGES = {
        PARSE_ERROR: "Parse error",
        INVALID_REQUEST: "Invalid Request",
        METHOD_NOT_FOUND: "Method not found",
        INVALID_PARAMS: "Invalid params",
        INTERNAL_ERROR: "Internal error",
    }

    @classmethod
    def create_error_response(
        cls,
        code: int,
        message: Optional[str] = None,
        data: Optional[Any] = None,
        request_id: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """Create a JSON-RPC 2.0 error response."""
        error_message = message or cls.ERROR_MESSAGES.get(code, "Server error")

        error_obj = {"code": code, "message": error_message}
        if data is not None:
            error_obj["data"] = data

        return {"jsonrpc": "2.0", "error": error_obj, "id": request_id}


class ConnectionClosedException(WebSocketRPCException):
    """Raised when trying to use a closed WebSocket connection."""

    pass


class InvalidJSONRPCException(WebSocketRPCException):
    """Raised when JSON-RPC request format is invalid."""

    pass


class MethodNotFoundException(WebSocketRPCException):
    """Raised when requested method is not found in registry."""

    pass

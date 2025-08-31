"""
JSON-RPC 2.0 Protocol Implementation.

This module handles JSON-RPC 2.0 request/response parsing, validation,
and protocol compliance according to the specification.
"""

import json
import uuid
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from .exceptions import InvalidJSONRPCException, JSONRPCError


class JSONRPCRequest(BaseModel):
    """JSON-RPC 2.0 Request object."""

    jsonrpc: str = Field(default="2.0", pattern="^2\\.0$")
    method: str = Field(..., min_length=1)
    params: list[Any] | dict[str, Any] | None = None
    id: str | int | None = None

    @property
    def is_notification(self) -> bool:
        """Check if this is a notification (no id field)."""
        return self.id is None

    def model_dump_json(self, **kwargs) -> str:
        """Override to ensure jsonrpc field is always included."""
        data = self.model_dump(**kwargs)
        data["jsonrpc"] = "2.0"
        return json.dumps(data)


class JSONRPCResponse(BaseModel):
    """JSON-RPC 2.0 Response object."""

    jsonrpc: str = Field(default="2.0", pattern="^2\\.0$")
    result: Any | None = None
    error: dict[str, Any] | None = None
    id: str | int | None = None

    @classmethod
    def model_validate(cls, data: Any):
        """Validate that either result or error is present, but not both."""
        if isinstance(data, dict):
            has_result = "result" in data
            has_error = "error" in data

            if has_result and has_error:
                msg = "Response cannot have both result and error"
                raise ValueError(msg)
            if not has_result and not has_error:
                msg = "Response must have either result or error"
                raise ValueError(msg)

        return super().model_validate(data)


class JSONRPCHandler:
    """
    JSON-RPC 2.0 Protocol Handler.

    Handles parsing, validation, and creation of JSON-RPC messages
    according to the specification.
    """

    def __init__(self):
        self.version = "2.0"

    def parse_request(self, data: str) -> JSONRPCRequest | list[JSONRPCRequest]:
        """
        Parse JSON-RPC request from string.

        Args:
            data: JSON string containing request(s)

        Returns:
            Single request or list of requests for batch calls

        Raises:
            InvalidJSONRPCException: If parsing fails
        """
        try:
            parsed_data = json.loads(data)
        except json.JSONDecodeError as e:
            msg = f"Invalid JSON: {e!s}"
            raise InvalidJSONRPCException(
                msg, code=JSONRPCError.PARSE_ERROR,
            )

        if isinstance(parsed_data, list):
            if not parsed_data:
                msg = "Invalid Request: empty array"
                raise InvalidJSONRPCException(
                    msg, code=JSONRPCError.INVALID_REQUEST,
                )

            requests = []
            for item in parsed_data:
                try:
                    request = JSONRPCRequest.model_validate(item)
                    requests.append(request)
                except ValidationError as e:
                    msg = f"Invalid Request: {e!s}"
                    raise InvalidJSONRPCException(
                        msg, code=JSONRPCError.INVALID_REQUEST,
                    )
            return requests

        try:
            return JSONRPCRequest.model_validate(parsed_data)
        except ValidationError as e:
            msg = f"Invalid Request: {e!s}"
            raise InvalidJSONRPCException(
                msg, code=JSONRPCError.INVALID_REQUEST,
            )

    def create_response(
        self,
        result: Any = None,
        error: dict[str, Any] | None = None,
        request_id: str | int | None = None,
    ) -> JSONRPCResponse:
        """Create a JSON-RPC 2.0 response."""
        if error is not None:
            return JSONRPCResponse(error=error, id=request_id)
        return JSONRPCResponse(result=result, id=request_id)

    def create_error_response(
        self,
        code: int,
        message: str | None = None,
        data: Any | None = None,
        request_id: Any | None = None,
    ) -> JSONRPCResponse:
        """Create a JSON-RPC 2.0 error response."""
        error_data = JSONRPCError.create_error_response(
            code=code, message=message, data=data, request_id=request_id,
        )
        return JSONRPCResponse.model_validate(error_data)

    def create_notification(
        self, method: str, params: list[Any] | dict[str, Any] | None = None,
    ) -> JSONRPCRequest:
        """Create a JSON-RPC 2.0 notification (request without id)."""
        return JSONRPCRequest(method=method, params=params)

    def create_request(
        self,
        method: str,
        params: list[Any] | dict[str, Any] | None = None,
        request_id: str | int | None = None,
    ) -> JSONRPCRequest:
        """Create a JSON-RPC 2.0 request."""
        if request_id is None:
            request_id = str(uuid.uuid4())
        return JSONRPCRequest(method=method, params=params, id=request_id)

    def serialize_response(self, response: JSONRPCResponse) -> str:
        """Serialize response to JSON string."""
        return response.model_dump_json(exclude_none=True)

    def serialize_batch_response(self, responses: list[JSONRPCResponse]) -> str:
        """Serialize batch responses to JSON string."""
        if not responses:
            return ""

        response_data = [
            response.model_dump(exclude_none=True) for response in responses
        ]
        return json.dumps(response_data)

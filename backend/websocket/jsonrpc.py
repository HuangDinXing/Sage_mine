"""
JSON-RPC 2.0 Protocol Implementation.

This module handles JSON-RPC 2.0 request/response parsing, validation,
and protocol compliance according to the specification.
"""

import json
import uuid
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, ValidationError

from .exceptions import InvalidJSONRPCException, JSONRPCError


class JSONRPCRequest(BaseModel):
    """JSON-RPC 2.0 Request object."""

    jsonrpc: str = Field(default="2.0", pattern="^2\\.0$")
    method: str = Field(..., min_length=1)
    params: Optional[Union[List[Any], Dict[str, Any]]] = None
    id: Optional[Union[str, int, None]] = None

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
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    id: Optional[Union[str, int, None]] = None

    @classmethod
    def model_validate(cls, data: Any):
        """Validate that either result or error is present, but not both."""
        if isinstance(data, dict):
            has_result = "result" in data
            has_error = "error" in data

            if has_result and has_error:
                raise ValueError("Response cannot have both result and error")
            if not has_result and not has_error:
                raise ValueError("Response must have either result or error")

        return super().model_validate(data)


class JSONRPCHandler:
    """
    JSON-RPC 2.0 Protocol Handler.

    Handles parsing, validation, and creation of JSON-RPC messages
    according to the specification.
    """

    def __init__(self):
        self.version = "2.0"

    def parse_request(self, data: str) -> Union[JSONRPCRequest, List[JSONRPCRequest]]:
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
            raise InvalidJSONRPCException(
                f"Invalid JSON: {str(e)}", code=JSONRPCError.PARSE_ERROR
            )

        # Handle batch requests
        if isinstance(parsed_data, list):
            if not parsed_data:  # Empty array
                raise InvalidJSONRPCException(
                    "Invalid Request: empty array", code=JSONRPCError.INVALID_REQUEST
                )

            requests = []
            for item in parsed_data:
                try:
                    request = JSONRPCRequest.model_validate(item)
                    requests.append(request)
                except ValidationError as e:
                    raise InvalidJSONRPCException(
                        f"Invalid Request: {str(e)}", code=JSONRPCError.INVALID_REQUEST
                    )
            return requests

        # Handle single request
        try:
            return JSONRPCRequest.model_validate(parsed_data)
        except ValidationError as e:
            raise InvalidJSONRPCException(
                f"Invalid Request: {str(e)}", code=JSONRPCError.INVALID_REQUEST
            )

    def create_response(
        self,
        result: Any = None,
        error: Optional[Dict[str, Any]] = None,
        request_id: Optional[Union[str, int]] = None,
    ) -> JSONRPCResponse:
        """Create a JSON-RPC 2.0 response."""
        if error is not None:
            return JSONRPCResponse(error=error, id=request_id)
        else:
            return JSONRPCResponse(result=result, id=request_id)

    def create_error_response(
        self,
        code: int,
        message: Optional[str] = None,
        data: Optional[Any] = None,
        request_id: Optional[Any] = None,
    ) -> JSONRPCResponse:
        """Create a JSON-RPC 2.0 error response."""
        error_data = JSONRPCError.create_error_response(
            code=code, message=message, data=data, request_id=request_id
        )
        return JSONRPCResponse.model_validate(error_data)

    def create_notification(
        self, method: str, params: Optional[Union[List[Any], Dict[str, Any]]] = None
    ) -> JSONRPCRequest:
        """Create a JSON-RPC 2.0 notification (request without id)."""
        return JSONRPCRequest(method=method, params=params)

    def create_request(
        self,
        method: str,
        params: Optional[Union[List[Any], Dict[str, Any]]] = None,
        request_id: Optional[Union[str, int]] = None,
    ) -> JSONRPCRequest:
        """Create a JSON-RPC 2.0 request."""
        if request_id is None:
            request_id = str(uuid.uuid4())
        return JSONRPCRequest(method=method, params=params, id=request_id)

    def serialize_response(self, response: JSONRPCResponse) -> str:
        """Serialize response to JSON string."""
        return response.model_dump_json(exclude_none=True)

    def serialize_batch_response(self, responses: List[JSONRPCResponse]) -> str:
        """Serialize batch responses to JSON string."""
        if not responses:
            # If all requests were notifications, return nothing
            return ""

        response_data = [
            response.model_dump(exclude_none=True) for response in responses
        ]
        return json.dumps(response_data)

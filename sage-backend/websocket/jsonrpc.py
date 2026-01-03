
import json
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from .exceptions import InvalidJSONRPCError, JSONRPCError


class JSONRPCRequest(BaseModel):
    jsonrpc: str = Field(default="2.0", frozen=True)
    method: str = Field(..., min_length=1)
    params: list[Any] | dict[str, Any] | None = None
    id: str | int | float | None = None

    @property
    def is_notification(self) -> bool:
        return self.id is None


class JSONRPCErrorObject(BaseModel):
    code: int
    message: str
    data: Any | None = None


class JSONRPCResponse(BaseModel):
    jsonrpc: str = Field(default="2.0", frozen=True)
    result: Any | None = None
    error: JSONRPCErrorObject | None = None
    id: str | int | float | None = None


class JSONRPCHandler:
    @staticmethod
    def parse_request(data: str) -> JSONRPCRequest | list[JSONRPCRequest]:
        """
        Parse JSON-RPC request from string.

        Args:
            data: JSON string containing request(s)

        Returns:
            Single request or list of requests for batch calls

        Raises:
            InvalidJSONRPCError: If parsing fails
        """
        try:
            parsed_data = json.loads(data)
        except json.JSONDecodeError as e:
            msg = f"Invalid JSON: {e!s}"
            raise InvalidJSONRPCError(msg, code=JSONRPCError.INVALID_REQUEST) from e

        if isinstance(parsed_data, list):
            if not parsed_data:
                msg = "Invalid Request: empty array"
                raise InvalidJSONRPCError(msg, code=JSONRPCError.INVALID_REQUEST)

            requests = []
            for item in parsed_data:
                try:
                    request = JSONRPCRequest.model_validate(item)
                    requests.append(request)
                except ValidationError as e:
                    msg = f"Invalid Request: {e!s}"
                    raise InvalidJSONRPCError(
                        msg,
                        code=JSONRPCError.INVALID_REQUEST,
                    ) from e
            return requests

        try:
            return JSONRPCRequest.model_validate(parsed_data)
        except ValidationError as e:
            msg = f"Invalid Request: {e!s}"
            raise InvalidJSONRPCError(msg, code=JSONRPCError.INVALID_REQUEST) from e

    @staticmethod
    def create_response(
        result: Any = None,
        error: dict[str, Any] | None = None,
        request_id: str | float | None = None,
    ) -> JSONRPCResponse:
        if result is not None and error is not None:
            msg = "JSON-RPC response cannot have both result and error"
            raise ValueError(msg)
        if error is not None:
            error_obj = JSONRPCErrorObject(**error)
            return JSONRPCResponse(error=error_obj, id=request_id)
        return JSONRPCResponse(result=result, id=request_id)

    @staticmethod
    def create_error_response(
        code: int,
        message: str | None = None,
        data: Any | None = None,
        request_id: Any | None = None,
    ) -> JSONRPCResponse:
        error_data = JSONRPCError.create_error_response(
            code=code,
            message=message,
            data=data,
            request_id=request_id,
        )
        return JSONRPCResponse.model_validate(error_data)

    @staticmethod
    def create_notification(
        method: str,
        params: list[Any] | dict[str, Any] | None = None,
    ) -> JSONRPCRequest:
        return JSONRPCRequest(method=method, params=params)

    @staticmethod
    def serialize_response(response: JSONRPCResponse) -> str:
        return response.model_dump_json(exclude_none=True)

    @staticmethod
    def serialize_batch_response(responses: list[JSONRPCResponse]) -> str:
        if not responses:
            return ""

        response_data = [
            response.model_dump(exclude_none=True) for response in responses
        ]
        return json.dumps(response_data)

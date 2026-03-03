from uuid import UUID, uuid4

from fastapi import WebSocket
from fastapi.websockets import WebSocketState

from utils.logging_config import get_logger

from .context import RPCContext
from .jsonrpc import JSONRPCHandler, JSONRPCRequest, JSONRPCResponse
from .method_registry import MethodRegistry

logger = get_logger(__name__)


class ConnectionManager:
    def __init__(
        self,
        method_registry: MethodRegistry,
    ):
        self._connections: dict[UUID, WebSocket] = {}
        self.__method_registry = method_registry

    async def connect(
        self,
        websocket: WebSocket,
        client_id: UUID | None = None,
    ) -> UUID:
        if client_id is None:
            client_id = uuid4()

        await websocket.accept()

        self._connections[client_id] = websocket

        return client_id

    async def disconnect(self, client_id: UUID) -> None:
        connection = self._connections.pop(client_id, None)

        if connection and connection.client_state != WebSocketState.DISCONNECTED:
            try:
                await connection.close()
            except RuntimeError as e:
                logger.debug(
                    "websocket_already_closed",
                    client_id=str(client_id),
                    error=str(e),
                )
            except Exception:
                logger.exception("websocket_close_error", client_id=str(client_id))

    async def send_message(
        self,
        client_id: UUID,
        message: JSONRPCRequest,
    ) -> bool:
        connection = self._connections.get(client_id)

        if not connection:
            return False

        try:
            await connection.send_text(message.model_dump_json())
        except Exception:
            logger.exception("websocket_send_message_failed", client_id=str(client_id))
            await self.disconnect(client_id)
            return False

        return True

    async def handle_message(
        self,
        client_id: UUID,
        user_id: UUID,
        message: str,
    ) -> str | None:
        connection = self._connections.get(client_id)

        if not connection:
            return None

        try:
            requests = JSONRPCHandler.parse_request(message)

            if isinstance(requests, list):
                responses = []
                for request in requests:
                    response = await self._handle_single_request(
                        client_id,
                        user_id,
                        request,
                    )
                    if response is not None:
                        responses.append(response)

                if responses:
                    return JSONRPCHandler.serialize_batch_response(responses)
                return None

            response = await self._handle_single_request(
                client_id,
                user_id,
                requests,
            )

            if response is not None:
                return JSONRPCHandler.serialize_response(response)

        except Exception as e:
            logger.exception(
                "websocket_handle_message_failed",
                client_id=str(client_id),
                error=str(e),
            )
            error_response = JSONRPCHandler.create_error_response(
                code=-32700,
                message="Parse error",
                data=str(e),
            )
            return JSONRPCHandler.serialize_response(error_response)

        return None

    async def _handle_single_request(
        self,
        client_id: UUID,
        user_id: UUID,
        request: JSONRPCRequest,
    ) -> JSONRPCResponse | None:
        try:
            result = await self.__method_registry.call_method(
                name=request.method,
                context=RPCContext(
                    client_id=client_id,
                    user_id=user_id,
                ),
                params=request.params,
            )

            if not request.is_notification:
                return JSONRPCHandler.create_response(
                    result=result,
                    request_id=request.id,
                )
        except Exception as e:
            logger.exception(
                "websocket_method_call_failed",
                method=request.method,
                client_id=str(client_id),
                error=str(e),
            )

            if not request.is_notification:
                code = getattr(e, "code", -32603)
                return JSONRPCHandler.create_error_response(
                    code=code,
                    message=str(e),
                    request_id=request.id,
                )

        return None

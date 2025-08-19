import logging
from typing import Optional

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from containers import ApplicationContainer
from websocket.connection_manager import ConnectionManager

logger = logging.getLogger("routers.system")

router = APIRouter(tags=["system"])


@router.websocket("/agent")
@inject
async def websocket_endpoint(
    websocket: WebSocket,
    client_id: Optional[str] = None,
    connection_manager: ConnectionManager = Depends(
        Provide[ApplicationContainer.connection_manager]
    ),
):
    """
    WebSocket endpoint for agent communication using JSON-RPC 2.0 with global method registry.

    This endpoint uses the global method registry to automatically discover and handle
    all registered RPC methods from any module.

    Args:
        websocket: WebSocket connection instance
        client_id: Optional client identifier for connection tracking
    """

    client_id = await connection_manager.connect(websocket, client_id)

    try:
        while True:
            data = await websocket.receive_text()
            logger.debug(f"Received message from client {client_id}: {data}")

            response = await connection_manager.handle_message(client_id, data)

            if response:
                logger.debug(f"Sending response to client {client_id}: {response}")
                await websocket.send_text(response)

    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected")
        connection_manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"Error in WebSocket connection for client {client_id}: {e}")
        connection_manager.disconnect(client_id)

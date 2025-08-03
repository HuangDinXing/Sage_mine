"""
WebSocket Connection Manager for JSON-RPC 2.0.

This module provides connection management, broadcasting,
and client session handling for WebSocket RPC connections.
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4

from fastapi import WebSocket, WebSocketDisconnect

from .exceptions import ConnectionClosedException
from .jsonrpc import JSONRPCHandler, JSONRPCRequest, JSONRPCResponse
from .method_registry import MethodRegistry, default_registry

logger = logging.getLogger("websocket.connection_manager")


class WebSocketConnection:
    """Represents a single WebSocket connection with metadata."""

    def __init__(self, websocket: WebSocket, client_id: str):
        self.websocket = websocket
        self.client_id = client_id
        self.connected_at = asyncio.get_event_loop().time()
        self.metadata: Dict[str, Any] = {}
        self._closed = False

    async def send_text(self, data: str) -> bool:
        """
        Send text data to the WebSocket.

        Returns:
            True if sent successfully, False if connection is closed
        """
        if self._closed:
            return False

        try:
            await self.websocket.send_text(data)
            return True
        except Exception as e:
            logger.warning(f"Failed to send data to client {self.client_id}: {e}")
            self._closed = True
            return False

    async def send_json(self, data: Dict[str, Any]) -> bool:
        """Send JSON data to the WebSocket."""
        return await self.send_text(json.dumps(data))

    def close(self):
        """Mark connection as closed."""
        self._closed = True

    @property
    def is_closed(self) -> bool:
        """Check if connection is closed."""
        return self._closed


class ConnectionManager:
    """
    Manages WebSocket connections and handles JSON-RPC communication.

    Features:
    - Connection lifecycle management
    - Broadcasting to multiple clients
    - JSON-RPC request/response handling
    """

    def __init__(self, method_registry: Optional[MethodRegistry] = None):
        self.connections: Dict[str, WebSocketConnection] = {}
        self.method_registry = method_registry or default_registry
        self.jsonrpc_handler = JSONRPCHandler()
        self.logger = logging.getLogger("websocket.connection_manager")

    async def connect(
        self, websocket: WebSocket, client_id: Optional[str] = None
    ) -> str:
        """
        Accept a new WebSocket connection.

        Args:
            websocket: FastAPI WebSocket instance
            client_id: Optional client identifier

        Returns:
            Client ID for the connection
        """
        if client_id is None:
            client_id = str(uuid4())

        await websocket.accept()

        connection = WebSocketConnection(websocket, client_id)
        self.connections[client_id] = connection

        self.logger.info(
            f"Client {client_id} connected. Total connections: {len(self.connections)}"
        )

        # Notify about new connection
        await self._notify_connection_event("client_connected", client_id)

        return client_id

    def disconnect(self, client_id: str):
        """
        Disconnect a client.

        Args:
            client_id: Client identifier
        """
        if client_id in self.connections:
            connection = self.connections[client_id]
            connection.close()

            del self.connections[client_id]

            self.logger.info(
                f"Client {client_id} disconnected. Total connections: {len(self.connections)}"
            )

            # Notify about disconnection (async, best effort)
            asyncio.create_task(
                self._notify_connection_event("client_disconnected", client_id)
            )

    def get_connection(self, client_id: str) -> Optional[WebSocketConnection]:
        """Get connection by client ID."""
        return self.connections.get(client_id)

    async def send_to_client(self, client_id: str, message: str) -> bool:
        """Send message to a specific client."""
        connection = self.get_connection(client_id)
        if connection:
            return await connection.send_text(message)
        return False

    async def send_response_to_client(
        self, client_id: str, response: JSONRPCResponse
    ) -> bool:
        """Send JSON-RPC response to a specific client."""
        message = self.jsonrpc_handler.serialize_response(response)
        return await self.send_to_client(client_id, message)

    async def broadcast_to_all(self, message: str) -> int:
        """
        Broadcast message to all connected clients.

        Returns:
            Number of clients that received the message
        """
        sent_count = 0
        failed_clients = []

        for client_id, connection in self.connections.items():
            success = await connection.send_text(message)
            if success:
                sent_count += 1
            else:
                failed_clients.append(client_id)

        # Clean up failed connections
        for client_id in failed_clients:
            self.disconnect(client_id)

        return sent_count

    async def handle_message(self, client_id: str, message: str) -> Optional[str]:
        """
        Handle incoming JSON-RPC message from client.

        Args:
            client_id: Client identifier
            message: Raw message string

        Returns:
            Response message string (None for notifications)
        """
        connection = self.get_connection(client_id)
        if not connection:
            return None

        try:
            # Parse JSON-RPC request(s)
            requests = self.jsonrpc_handler.parse_request(message)

            # Handle batch requests
            if isinstance(requests, list):
                responses = []
                for request in requests:
                    response = await self._handle_single_request(
                        client_id, request, connection
                    )
                    if (
                        response is not None
                    ):  # Don't include responses for notifications
                        responses.append(response)

                if responses:
                    return self.jsonrpc_handler.serialize_batch_response(responses)
                return None

            # Handle single request
            response = await self._handle_single_request(
                client_id, requests, connection
            )
            if response is not None:
                return self.jsonrpc_handler.serialize_response(response)
            return None

        except Exception as e:
            self.logger.error(f"Error handling message from client {client_id}: {e}")
            # Return parse error response
            error_response = self.jsonrpc_handler.create_error_response(
                code=-32700, message="Parse error", data=str(e)  # Parse error
            )
            return self.jsonrpc_handler.serialize_response(error_response)

    async def _handle_single_request(
        self, client_id: str, request: JSONRPCRequest, connection: WebSocketConnection
    ) -> Optional[JSONRPCResponse]:
        """Handle a single JSON-RPC request."""
        context = {
            "client_id": client_id,
            "connection": connection,
            "websocket": connection.websocket,
            "manager": self,
        }

        try:
            # Call the method
            result = await self.method_registry.call_method(
                name=request.method, params=request.params, context=context
            )

            # Create response (don't respond to notifications)
            if not request.is_notification:
                return self.jsonrpc_handler.create_response(
                    result=result, request_id=request.id
                )
            return None

        except Exception as e:
            self.logger.error(
                f"Error calling method '{request.method}' for client {client_id}: {e}"
            )

            # Don't respond to notifications even on error
            if request.is_notification:
                return None

            # Determine error code
            if hasattr(e, "code"):
                code = e.code
            else:
                code = -32603  # Internal error

            return self.jsonrpc_handler.create_error_response(
                code=code, message=str(e), request_id=request.id
            )

    async def _notify_connection_event(self, event_type: str, client_id: str):
        """Notify about connection events."""
        try:
            notification = self.jsonrpc_handler.create_notification(
                method=f"system.{event_type}",
                params={
                    "client_id": client_id,
                    "timestamp": asyncio.get_event_loop().time(),
                },
            )
            message = notification.model_dump_json()

            # Broadcast to all other clients
            await self.broadcast_to_all(message)
        except Exception as e:
            self.logger.error(f"Error sending connection event notification: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """Get connection statistics."""
        return {
            "total_connections": len(self.connections),
            "total_groups": len(self.groups),
            "groups": {name: len(clients) for name, clients in self.groups.items()},
            "registered_methods": self.method_registry.list_methods(),
        }

"""Client notification service module.

This module provides the Notification class for sending various types of
notifications to WebSocket clients using JSON-RPC protocol. It handles
message delivery, error notifications, and operation notifications.
"""

from typing import Any, Dict, List

from websocket.connection_manager import ConnectionManager
from websocket.jsonrpc import JSONRPCHandler


class Notification:
    """Service for sending notifications to WebSocket clients.

    This class handles the delivery of different types of notifications to
    WebSocket clients using JSON-RPC protocol. It supports sending regular
    messages, error notifications, and structured operation notifications.

    Attributes:
        __connection_manager (ConnectionManager): WebSocket connection manager.
        __jsonrpc_handler (JSONRPCHandler): JSON-RPC protocol handler.
    """

    def __init__(
        self,
        connection_manager: ConnectionManager,
        jsonrpc_handler: JSONRPCHandler,
    ) -> None:
        """Initialize the Notification service.

        Args:
            connection_manager (ConnectionManager): Manager for WebSocket connections.
            jsonrpc_handler (JSONRPCHandler): Handler for JSON-RPC message formatting.
        """
        self.__connection_manager = connection_manager
        self.__jsonrpc_handler = jsonrpc_handler

    async def notify_client(
        self, client_id: str, type: str, data: Any | Dict[str, Any]
    ) -> bool:
        """Send a notification to a specific client.

        Creates a JSON-RPC notification message and sends it to the specified
        client through the WebSocket connection manager.

        Args:
            client_id (str): WebSocket client identifier.
            type (str): Notification type/method name.
            data (Any | Dict[str, Any]): Notification payload data.

        Returns:
            bool: True if notification was sent successfully.

        Raises:
            Exception: If notification creation or sending fails.
        """
        request = self.__jsonrpc_handler.create_notification(method=type, params=data)

        await self.__connection_manager.send_message(
            client_id=client_id, message=request
        )

        return True

    async def send_message(self, client_id: str, message: str) -> bool:
        """Send a text message notification to a client.

        Sends a regular text message notification to the specified client.

        Args:
            client_id (str): WebSocket client identifier.
            message (str): Text message to send.

        Returns:
            bool: True if message was sent successfully.
        """
        return await self.notify_client(
            client_id=client_id, type="message", data={"message": message}
        )

    async def send_error(self, client_id: str, error_message: str) -> bool:
        """Send an error notification to a client.

        Sends an error notification with the specified error message to
        inform the client of any issues or failures.

        Args:
            client_id (str): WebSocket client identifier.
            error_message (str): Error message to send.

        Returns:
            bool: True if error notification was sent successfully.
        """
        return await self.notify_client(
            client_id=client_id, type="error", data={"message": error_message}
        )

    async def send_operations(
        self, client_id: str, operations: List[Dict[str, Any]]
    ) -> bool:
        """Send operation notifications to a client.

        Sends a list of structured operations (typically modification operations
        for thesis content) to the client for processing.

        Args:
            client_id (str): WebSocket client identifier.
            operations (List[Dict[str, Any]]): List of operation dictionaries.

        Returns:
            bool: True if operations were sent successfully.
        """
        return await self.notify_client(
            client_id=client_id, type="operations", data={"operations": operations}
        )

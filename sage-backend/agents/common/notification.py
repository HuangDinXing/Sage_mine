from typing import Any
from uuid import UUID

from websocket.connection_manager import ConnectionManager
from websocket.jsonrpc import JSONRPCHandler


class Notification:
    """Service for sending notifications to WebSocket clients."""

    def __init__(self, connection_manager: ConnectionManager) -> None:
        self.__connection_manager = connection_manager

    async def notify_client(
        self,
        client_id: UUID,
        notification_type: str,
        data: dict[str, Any],
    ) -> bool:
        """Send a notification to a specific client.

        Args:
            client_id (UUID): WebSocket client identifier.
            notification_type (str): Notification type/method name.
            data (dict[str, Any]): Notification payload data.

        Returns:
            bool: True if notification was sent successfully.

        Raises:
            Exception: If notification creation or sending fails.
        """
        request = JSONRPCHandler.create_notification(
            method=notification_type, params=data
        )

        await self.__connection_manager.send_message(
            client_id=client_id,
            message=request,
        )

        return True

    async def send_message(self, client_id: UUID, message: str) -> bool:
        """Send a text message notification to a client.

        Sends a regular text message notification to the specified client.

        Args:
            client_id (UUID): WebSocket client identifier.
            message (str): Text message to send.

        Returns:
            bool: True if message was sent successfully.
        """
        return await self.notify_client(
            client_id=client_id,
            notification_type="message",
            data={"message": message},
        )

    async def send_error(self, client_id: UUID, error_message: str) -> bool:
        """Send an error notification to a client.

        Sends an error notification with the specified error message to
        inform the client of any issues or failures.

        Args:
            client_id (UUID): WebSocket client identifier.
            error_message (str): Error message to send.

        Returns:
            bool: True if error notification was sent successfully.
        """
        return await self.notify_client(
            client_id=client_id,
            notification_type="error",
            data={"message": error_message},
        )

    async def send_operations(
        self,
        client_id: UUID,
        operations: list[dict[str, Any]],
    ) -> bool:
        """Send operation notifications to a client.

        Sends a list of structured operations (typically modification operations
        for thesis content) to the client for processing.

        Args:
            client_id (UUID): WebSocket client identifier.
            operations (List[Dict[str, Any]]): List of operation dictionaries.

        Returns:
            bool: True if operations were sent successfully.
        """
        return await self.notify_client(
            client_id=client_id,
            notification_type="operations",
            data={"operations": operations},
        )

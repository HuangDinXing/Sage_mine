import asyncio
from typing import Any
from uuid import UUID

import structlog
from pydantic import BaseModel

logger = structlog.get_logger()


class StreamEvent(BaseModel):
    """A single server-sent event destined for a chat stream."""

    event: str
    data: dict[str, Any]


# Sentinel placed on the queue to signal the stream has ended.
STREAM_END = StreamEvent(event="done", data={})


class Notification:
    """Service for pushing events to per-client SSE streams.

    Each chat request opens a stream (an asyncio.Queue) keyed by client_id.
    The agent pipeline pushes events into the queue; the SSE endpoint drains
    it and forwards events to the HTTP response.
    """

    def __init__(self) -> None:
        self.__streams: dict[UUID, asyncio.Queue[StreamEvent]] = {}

    def open_stream(self, client_id: UUID) -> asyncio.Queue[StreamEvent]:
        queue: asyncio.Queue[StreamEvent] = asyncio.Queue()
        self.__streams[client_id] = queue
        return queue

    def close_stream(self, client_id: UUID) -> None:
        self.__streams.pop(client_id, None)

    async def end_stream(self, client_id: UUID) -> None:
        """Signal the consumer that no more events will follow."""
        queue = self.__streams.get(client_id)
        if queue:
            await queue.put(STREAM_END)

    async def notify_client(
        self,
        client_id: UUID,
        notification_type: str,
        data: dict[str, Any],
    ) -> bool:
        """Push an event to a specific client's stream.

        Args:
            client_id (UUID): Stream identifier.
            notification_type (str): Event type name.
            data (dict[str, Any]): Event payload data.

        Returns:
            bool: True if the event was queued, False if no stream is open.
        """
        queue = self.__streams.get(client_id)

        if not queue:
            logger.warning(
                "notification_stream_not_found",
                client_id=str(client_id),
                notification_type=notification_type,
            )
            return False

        await queue.put(StreamEvent(event=notification_type, data=data))
        return True

    async def send_message(self, client_id: UUID, message: str) -> bool:
        """Send a text message event to a client.

        Args:
            client_id (UUID): Stream identifier.
            message (str): Text message to send.

        Returns:
            bool: True if message was queued successfully.
        """
        return await self.notify_client(
            client_id=client_id,
            notification_type="message",
            data={"message": message},
        )

    async def send_message_start(self, client_id: UUID) -> bool:
        """Signal that a new streamed assistant message begins."""
        return await self.notify_client(
            client_id=client_id,
            notification_type="message_start",
            data={},
        )

    async def send_message_chunk(self, client_id: UUID, text: str) -> bool:
        """Send an incremental text chunk of the current assistant message."""
        return await self.notify_client(
            client_id=client_id,
            notification_type="message_chunk",
            data={"message": text},
        )

    async def send_message_end(self, client_id: UUID) -> bool:
        """Signal that the current streamed assistant message is complete."""
        return await self.notify_client(
            client_id=client_id,
            notification_type="message_end",
            data={},
        )

    async def send_error(self, client_id: UUID, error_message: str) -> bool:
        """Send an error event to a client.

        Args:
            client_id (UUID): Stream identifier.
            error_message (str): Error message to send.

        Returns:
            bool: True if error event was queued successfully.
        """
        return await self.notify_client(
            client_id=client_id,
            notification_type="error",
            data={"message": error_message},
        )

"""Agent chat models."""

from uuid import UUID

from pydantic import BaseModel


class ChatRequestData(BaseModel):
    message: str
    conversation_id: UUID
    thesis_id: UUID
    user_id: UUID
    client_id: UUID

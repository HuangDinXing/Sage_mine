"""Conversation models."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Message(BaseModel):
    type: str
    content: str


class ConversationCreateRequest(BaseModel):
    name: str | None = None
    thesis_id: UUID = Field(..., description="Associated thesis ID")


class ConversationCreateData(BaseModel):
    thesis_id: UUID
    name: str | None = None


class ConversationUpdateRequest(BaseModel):
    name: str = Field(..., min_length=1, description="Conversation name")


class ConversationUpdateData(BaseModel):
    conversation_id: UUID
    name: str


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    thesis_id: UUID = Field(..., description="Associated thesis ID")
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None


class ConversationDetail(ConversationResponse):
    messages: list[Message] = Field(default_factory=list)

"""Conversation models."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Message(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type: str
    content: str


class ConversationCreateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str | None = None
    thesis_id: UUID = Field(..., description="Associated thesis ID")


class ConversationCreateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    thesis_id: UUID
    name: str | None = None


class ConversationUpdateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., min_length=1, description="Conversation name")


class ConversationUpdateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conversation_id: UUID
    name: str


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    thesis_id: UUID = Field(..., description="Associated thesis ID")
    created_at: datetime.datetime
    updated_at: datetime.datetime

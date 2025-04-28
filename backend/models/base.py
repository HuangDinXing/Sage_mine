import datetime
from typing import List, Optional
from uuid import UUID

from langgraph.graph import MessagesState
from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    id: str
    filename: str


class QueryState(MessagesState):
    file_context: Optional[str] = None


class Message(BaseModel):
    type: str = Field(...)
    content: str = Field(...)


class Conversation(BaseModel):
    id: UUID = Field(...)
    name: str = Field(...)
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

    class Config:
        from_attributes = True


class ConversationUpdate(BaseModel):
    name: Optional[str] = None


class ConversationDetail(Conversation):
    messages: List[Message] = Field(default_factory=list)


class Response(BaseModel):
    answer: str = Field(...)
    conversation: Conversation = Field(...)

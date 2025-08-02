import datetime
from typing import TYPE_CHECKING, Generic, List, Optional, TypeVar
from uuid import UUID

from langgraph.graph import MessagesState
from pydantic import BaseModel, ConfigDict, EmailStr, Field

if TYPE_CHECKING:
    from .thesis import Thesis

DataT = TypeVar("DataT")


class APIResponse(BaseModel, Generic[DataT]):
    """Standard API response format."""

    message: str = Field(..., description="Response message")
    data: Optional[DataT] = Field(None, description="Response data")

    @classmethod
    def success(
        cls, message: str = "Success", data: Optional[DataT] = None
    ) -> "APIResponse[DataT]":
        return cls(message=message, data=data)

    @classmethod
    def error(
        cls, message: str = "Error", data: Optional[DataT] = None
    ) -> "APIResponse[DataT]":
        return cls(message=message, data=data)


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    email: str
    created_at: datetime.datetime


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Optional[UserResponse] = None


class TokenRefresh(BaseModel):
    refresh_token: str


class PasswordReset(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6)


class DocumentMetadata(BaseModel):
    id: str
    filename: str


class QueryState(MessagesState):
    file_context: Optional[str] = None


class Message(BaseModel):
    type: str
    content: str


class Conversation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    thesis_id: UUID = Field(..., description="Associated thesis ID")
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None


class ConversationUpdate(BaseModel):
    name: Optional[str] = None
    thesis_id: UUID = Field(..., description="Associated thesis ID")


class ConversationDetail(Conversation):
    messages: List[Message] = Field(default_factory=list)


class Response(BaseModel):
    answer: str
    conversation: Conversation


class ImageBase(BaseModel):
    alt: str = Field(..., min_length=1, max_length=255)


class ImageCreate(ImageBase):
    thesis_id: UUID


class ImageUpdate(BaseModel):
    alt: Optional[str] = Field(None, min_length=1, max_length=255)


class Image(ImageBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    url: str
    thesis_id: UUID
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None


class ChatbotState(MessagesState):
    thesis: "Thesis"

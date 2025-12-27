from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field

if TYPE_CHECKING:
    import datetime
    from uuid import UUID

    from models.rules import Rule

DataT = TypeVar("DataT")


class APIResponse[DataT](BaseModel):
    """Standard API response format."""

    message: str = Field(..., description="Response message")
    data: DataT | None = Field(None, description="Response data")

    @classmethod
    def success(
        cls,
        message: str = "Success",
        data: DataT | None = None,
    ) -> APIResponse[DataT]:
        return cls(message=message, data=data)

    @classmethod
    def error(
        cls,
        message: str = "Error",
        data: DataT | None = None,
    ) -> APIResponse[DataT]:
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
    token_type: str = Field(default="bearer", frozen=True)
    user: UserResponse | None = None


class TokenRefresh(BaseModel):
    refresh_token: str


class PasswordReset(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6)


class Message(BaseModel):
    type: str
    content: str


class Conversation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    thesis_id: UUID = Field(..., description="Associated thesis ID")
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None


class ConversationUpdate(BaseModel):
    name: str | None = None
    thesis_id: UUID = Field(..., description="Associated thesis ID")


class ConversationDetail(Conversation):
    messages: list[Message] = Field(default_factory=list)


class Response(BaseModel):
    answer: str
    conversation: Conversation


class ImageBase(BaseModel):
    alt: str = Field(..., min_length=1, max_length=255)


class ImageCreate(ImageBase):
    thesis_id: UUID


class ImageUpdate(BaseModel):
    alt: str | None = Field(None, min_length=1, max_length=255)


class Image(ImageBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    url: str
    thesis_id: UUID
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None


class Language(str, Enum):
    EN = "en"
    ZH_TW = "zh-TW"


class ApiKeyUpdate(BaseModel):
    api_key: str = Field(..., min_length=1, description="User's API key")


class UserConfigUpdate(BaseModel):
    language: Language = Field(
        ...,
        description="Preferred language (en, zh-TW)",
    )

    # User-provided custom rules as a list of Rule objects. If omitted, no changes will be made.
    custom_rules: list[Rule] | None = Field(
        None,
        description="User-provided custom rules as list of Rule objects",
    )


class UserConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    has_api_key: bool = Field(..., description="Whether user has configured API key")
    language: Language = Field(..., description="User's preferred language")
    custom_rules: list[Rule] | None = Field(
        None, description="User's custom rules as list of Rule objects",
    )
    created_at: datetime.datetime
    updated_at: datetime.datetime

import datetime
from typing import List, Optional
from uuid import UUID

from langgraph.graph import MessagesState
from pydantic import BaseModel, EmailStr, Field


# Authentication Models
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr = Field(...)
    password: str = Field(...)


class UserResponse(BaseModel):
    id: UUID
    username: str
    email: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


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


# Thesis related models
class AuthorBase(BaseModel):
    name: str = Field(..., min_length=1)
    email: Optional[str] = None


class AuthorCreate(AuthorBase):
    pass


class Author(AuthorBase):
    id: UUID = Field(...)
    thesis_id: UUID = Field(...)
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

    class Config:
        from_attributes = True


class KeywordBase(BaseModel):
    name: str = Field(..., min_length=1)


class KeywordCreate(KeywordBase):
    pass


class Keyword(KeywordBase):
    id: UUID = Field(...)
    thesis_id: UUID = Field(...)
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

    class Config:
        from_attributes = True


class ReferenceBase(BaseModel):
    entry_type: str = Field(..., min_length=1)
    cite_key: str = Field(..., min_length=1)
    title: Optional[str] = None
    author: Optional[str] = None
    year: Optional[int] = None
    journal: Optional[str] = None
    volume: Optional[str] = None
    number: Optional[str] = None
    pages: Optional[str] = None
    publisher: Optional[str] = None
    booktitle: Optional[str] = None
    url: Optional[str] = None
    note: Optional[str] = None


class ReferenceCreate(ReferenceBase):
    pass


class Reference(ReferenceBase):
    id: UUID = Field(...)
    thesis_id: UUID = Field(...)
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

    class Config:
        from_attributes = True


class ThesisBase(BaseModel):
    title: str = Field(..., min_length=1)
    content: Optional[str] = None


class ThesisCreate(ThesisBase):
    authors: List[AuthorCreate] = Field(default_factory=list)
    keywords: List[KeywordCreate] = Field(default_factory=list)
    references: List[ReferenceCreate] = Field(default_factory=list)


class ThesisUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1)
    content: Optional[str] = None
    authors: Optional[List[AuthorCreate]] = None
    keywords: Optional[List[KeywordCreate]] = None
    references: Optional[List[ReferenceCreate]] = None


class Thesis(ThesisBase):
    id: UUID = Field(...)
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None
    authors: List[Author] = Field(default_factory=list)
    keywords: List[Keyword] = Field(default_factory=list)
    references: List[Reference] = Field(default_factory=list)

    class Config:
        from_attributes = True

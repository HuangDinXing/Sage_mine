import datetime
from typing import Any, Generic, List, Optional, TypeVar
from uuid import UUID

from langgraph.graph import MessagesState
from pydantic import BaseModel, EmailStr, Field

# Generic type for data payload
DataT = TypeVar("DataT")


# Standard API Response Model
class APIResponse(BaseModel, Generic[DataT]):
    """統一的API響應格式"""

    message: str = Field(..., description="響應消息")
    data: Optional[DataT] = Field(None, description="響應數據")

    @classmethod
    def success(
        cls, message: str = "操作成功", data: Optional[DataT] = None
    ) -> "APIResponse[DataT]":
        """創建成功響應"""
        return cls(message=message, data=data)

    @classmethod
    def error(
        cls, message: str = "操作失敗", data: Optional[DataT] = None
    ) -> "APIResponse[DataT]":
        """創建錯誤響應"""
        return cls(message=message, data=data)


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
    type: str = Field(...)
    content: str = Field(...)


class Conversation(BaseModel):
    id: UUID = Field(...)
    name: str = Field(...)
    thesis_id: UUID = Field(..., description="關聯的論文ID")
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

    class Config:
        from_attributes = True


class ConversationUpdate(BaseModel):
    name: Optional[str] = None
    thesis_id: UUID = Field(..., description="關聯的論文ID")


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


# Thesis Format Models
class ThesisFormatBase(BaseModel):
    # === 模板設定 ===
    template_name: str = Field(
        default="thesis", description="模板名稱 (thesis/conference)"
    )

    # === 引用設定 ===
    csl_style: str = Field(
        default="ieee", description="CSL樣式 (ieee/nature/apa-numeric)"
    )

    # === 圖表設定 ===
    figure_caption_prefix: str = Field(default="圖", description="圖片前綴")
    table_caption_prefix: str = Field(default="表", description="表格前綴")
    equation_prefix: str = Field(default="公式", description="公式前綴")


class ThesisFormatCreate(ThesisFormatBase):
    pass


class ThesisFormatUpdate(BaseModel):
    template_name: str = Field(..., description="模板名稱 (thesis/conference)")
    csl_style: str = Field(..., description="CSL樣式 (ieee/nature/apa-numeric)")
    figure_caption_prefix: str = Field(..., description="圖片前綴")
    table_caption_prefix: str = Field(..., description="表格前綴")
    equation_prefix: str = Field(..., description="公式前綴")


class ThesisFormat(ThesisFormatBase):
    id: UUID = Field(..., description="格式設定ID")
    thesis_id: UUID = Field(..., description="論文ID")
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
    pdf_path: Optional[str] = None
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None
    authors: List[Author] = Field(default_factory=list)
    keywords: List[Keyword] = Field(default_factory=list)
    references: List[Reference] = Field(default_factory=list)
    format_settings: Optional[ThesisFormat] = None
    conversations: List[Conversation] = Field(default_factory=list)

    class Config:
        from_attributes = True


# Image related models
class ImageBase(BaseModel):
    alt: str = Field(..., min_length=1, max_length=255)


class ImageCreate(ImageBase):
    thesis_id: UUID = Field(...)


class ImageUpdate(BaseModel):
    alt: Optional[str] = Field(None, min_length=1, max_length=255)


class Image(ImageBase):
    id: UUID = Field(...)
    url: str = Field(...)  # This will be generated from path
    thesis_id: UUID = Field(...)
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

    class Config:
        from_attributes = True


class ChatbotState(MessagesState):
    thesis: Thesis

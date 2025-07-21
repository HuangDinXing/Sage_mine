import datetime
from typing import Any, Generic, List, Optional, TypeVar
from uuid import UUID

from langgraph.graph import MessagesState
from pydantic import BaseModel, EmailStr, Field, validator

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
    name: str = Field(
        ...,
        min_length=1,
        description="作者的完整姓名，可以是中文或英文。如果有多個作者請分別建立，支援格式：'張三'、'John Smith'、'Dr. Wang Li' 等",
    )
    email: Optional[str] = Field(
        None,
        description="作者的電子郵件地址，如果在文件中找到則填入，格式如：user@example.com",
    )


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
    name: str = Field(
        ...,
        min_length=1,
        description="論文的關鍵字或主題詞，每個關鍵字應該簡潔明確。可以是中英文，如：'人工智慧'、'machine learning'、'深度學習'、'computer vision' 等",
    )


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
    entry_type: str = Field(
        ...,
        min_length=1,
        description="參考文獻類型，如：'article'(期刊論文)、'book'(書籍)、'inproceedings'(會議論文)、'misc'(其他)、'techreport'(技術報告)、'website'(網站) 等",
    )
    cite_key: str = Field(
        ...,
        min_length=1,
        description="參考文獻的引用鍵，通常基於標題生成簡化版本，如：'smith2023deep'、'wang_ai_2022'、'brown_cnn_analysis' 等",
    )
    title: Optional[str] = Field(
        None, description="參考文獻的完整標題，保持原文格式，支援中英文"
    )
    author: Optional[str] = Field(
        None,
        description="參考文獻的作者姓名，多個作者用逗號分隔，如：'Smith, J., Brown, A.'、'王五, 李四' 等",
    )
    year: Optional[int] = Field(
        None, description="發表年份，四位數字格式，如：2023、2022、2021 等"
    )
    journal: Optional[str] = Field(
        None,
        description="期刊或會議名稱，如：'Nature'、'IEEE Transactions'、'中國科學' 等",
    )
    volume: Optional[str] = Field(
        None, description="期刊卷號，通常是數字，如：'15'、'vol. 3'、'第10卷' 等"
    )
    number: Optional[str] = Field(
        None, description="期刊期號，如：'3'、'no. 2'、'第4期' 等"
    )
    pages: Optional[str] = Field(
        None, description="頁碼範圍，如：'123-135'、'pp. 45-67'、'第23-45頁' 等"
    )
    publisher: Optional[str] = Field(
        None, description="出版商名稱，如：'Springer'、'ACM Press'、'科學出版社' 等"
    )
    booktitle: Optional[str] = Field(
        None,
        description="會議或書籍名稱，如：'Proceedings of ICML'、'Handbook of AI' 等",
    )
    url: Optional[str] = Field(
        None,
        description="參考文獻的網址連結，完整的 URL 格式，如：'https://example.com/paper.pdf'",
    )
    note: Optional[str] = Field(
        None,
        description="額外備註信息，如：'Online; accessed 2023-01-01'、'預印本'、'即將發表' 等",
    )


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
    title: str = Field(
        ...,
        min_length=1,
        description="論文的完整標題，應該簡潔明確地概括論文主題。支援中英文，如：'人工智慧在醫療診斷中的應用研究'、'Deep Learning for Medical Image Analysis' 等",
    )
    content: Optional[str] = Field(
        None,
        description="論文的完整內容，包含所有章節、段落、公式、圖表等。請保持原始的 Markdown 格式，包括標題層級(# ## ###)、列表、代碼塊、表格、圖片引用等格式",
    )


class ThesisCreate(ThesisBase):
    authors: List[AuthorCreate] = Field(
        default_factory=list,
        description="論文作者列表，每個作者包含姓名和可選的電子郵件。如果文件中沒有明確的作者信息，可以為空列表",
    )
    keywords: List[KeywordCreate] = Field(
        default_factory=list,
        description="論文關鍵字列表，用於描述論文的主要主題和研究領域。如果文件中沒有明確標註關鍵字，可以為空列表",
    )
    references: List[ReferenceCreate] = Field(
        default_factory=list,
        description="論文參考文獻列表，包含所有引用的文獻信息。如果文件中沒有參考文獻部分，可以為空列表",
    )

    @validator("title")
    def validate_title_for_extraction(cls, v):
        """驗證標題不為空（用於內容提取場景）"""
        if not v or not v.strip():
            raise ValueError("論文標題不能為空")
        return v.strip()

    @validator("content")
    def validate_content_for_extraction(cls, v):
        """驗證內容不為空（用於內容提取場景）"""
        if v is not None and not v.strip():
            raise ValueError("論文內容不能為空字符串")
        return v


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

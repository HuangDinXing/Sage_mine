"""Models 統一導出."""

# 通用型別
# Agent 相關
from .agent import (
    ChatRequestData,
)

# AnalysisTask 相關
from .analysis_task import (
    AnalysisTaskCreateData,
    AnalysisTaskResult,
    AnalysisTaskStatus,
    AnalysisTaskUpdateData,
)

# Auth 相關
from .auth import (
    PasswordReset,
    PasswordResetConfirm,
    Token,
    TokenRefresh,
)
from .base import APIResponse

# Conversation 相關
from .conversation import (
    ConversationCreateData,
    ConversationCreateRequest,
    ConversationDetail,
    ConversationResponse,
    ConversationUpdateData,
    ConversationUpdateRequest,
    Message,
)

# Image 相關
from .image import (
    Image,
    ImageCreateData,
    ImageCreateRequest,
    ImageResponse,
    ImageUpdateData,
    ImageUpdateRequest,
)

# Thesis 相關
from .thesis import (
    AnalysisTaskResult as ThesisAnalysisTaskResult,  # Re-export for backward compatibility
)
from .thesis import (
    Author,
    AuthorResponse,
    Keyword,
    KeywordResponse,
    Reference,
    ReferenceResponse,
    Thesis,
    ThesisCreateData,
    ThesisCreateRequest,
    ThesisFormat,
    ThesisFormatResponse,
    ThesisFormatUpdateData,
    ThesisFormatUpdateRequest,
    ThesisResponse,
    ThesisUpdateData,
    ThesisUpdateRequest,
)

# User 相關
from .user import (
    ApiKeyUpdateRequest,
    Language,
    Rule,
    UserConfigCreateData,
    UserConfigResponse,
    UserConfigUpdateData,
    UserConfigUpdateRequest,
    UserCreateData,
    UserCreateRequest,
    UserLogin,
    UserResponse,
)

__all__ = [
    # 通用型別
    "APIResponse",
    # AnalysisTask
    "AnalysisTaskCreateData",
    "AnalysisTaskResult",
    "AnalysisTaskStatus",
    "AnalysisTaskUpdateData",
    # User
    "ApiKeyUpdateRequest",
    # Thesis
    "Author",
    "AuthorResponse",
    # Agent
    "ChatRequestData",
    # Conversation
    "ConversationCreateData",
    "ConversationCreateRequest",
    "ConversationDetail",
    "ConversationResponse",
    "ConversationUpdateData",
    "ConversationUpdateRequest",
    # Image
    "Image",
    "ImageCreateData",
    "ImageCreateRequest",
    "ImageResponse",
    "ImageUpdateData",
    "ImageUpdateRequest",
    "Keyword",
    "KeywordResponse",
    "Language",
    "Message",
    # Auth
    "PasswordReset",
    "PasswordResetConfirm",
    "Reference",
    "ReferenceResponse",
    # Rules
    "Rule",
    "Thesis",
    "ThesisAnalysisTaskResult",
    "ThesisCreateData",
    "ThesisCreateRequest",
    "ThesisFormat",
    "ThesisFormatResponse",
    "ThesisFormatUpdateData",
    "ThesisFormatUpdateRequest",
    "ThesisResponse",
    "ThesisUpdateData",
    "ThesisUpdateRequest",
    "Token",
    "TokenRefresh",
    "UserConfigCreateData",
    "UserConfigResponse",
    "UserConfigUpdateData",
    "UserConfigUpdateRequest",
    "UserCreateData",
    "UserCreateRequest",
    "UserLogin",
    "UserResponse",
]

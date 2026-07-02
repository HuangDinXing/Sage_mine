"""Schemas 統一導出."""

# Agent 相關
from .agent import (
    ChatRequestData,
)

# Auth 相關
from .auth import (
    PasswordReset,
    PasswordResetConfirm,
    PasswordResetConfirmResponse,
    PasswordResetRequestResponse,
    Token,
    TokenRefresh,
    TokenRefreshResponse,
)
from .base import APIResponse

# Conversation 相關
from .conversation import (
    ConversationCreateData,
    ConversationCreateRequest,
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

# ReviewTask 相關
from .review_task import (
    ReviewIssue,
    ReviewTaskCreateData,
    ReviewTaskResult,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)

# Thesis 相關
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
    ThesisMetadata,
    ThesisMetadataResponse,
    ThesisMetadataUpdateData,
    ThesisMetadataUpdateRequest,
    ThesisResponse,
    ThesisSettings,
    ThesisSettingsResponse,
    ThesisSettingsUpdateData,
    ThesisSettingsUpdateRequest,
    ThesisUpdateData,
    ThesisUpdateRequest,
)

# User 相關
from .user import (
    AffiliationCreateData,
    AffiliationResponse,
    AffiliationUpdateData,
    AffiliationUpdateRequest,
    Language,
    ReviewerMode,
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
    # Affiliation
    "AffiliationCreateData",
    "AffiliationResponse",
    "AffiliationUpdateData",
    "AffiliationUpdateRequest",
    # Thesis
    "Author",
    "AuthorResponse",
    # Agent
    "ChatRequestData",
    # Conversation
    "ConversationCreateData",
    "ConversationCreateRequest",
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
    "PasswordResetConfirmResponse",
    "PasswordResetRequestResponse",
    "Reference",
    "ReferenceResponse",
    "ReviewIssue",
    # ReviewTask
    "ReviewTaskCreateData",
    "ReviewTaskResult",
    "ReviewTaskStatus",
    "ReviewTaskUpdateData",
    "ReviewerMode",
    # Rules
    "Rule",
    "Thesis",
    "ThesisCreateData",
    "ThesisCreateRequest",
    "ThesisMetadata",
    "ThesisMetadataResponse",
    "ThesisMetadataUpdateData",
    "ThesisMetadataUpdateRequest",
    "ThesisResponse",
    "ThesisSettings",
    "ThesisSettingsResponse",
    "ThesisSettingsUpdateData",
    "ThesisSettingsUpdateRequest",
    "ThesisUpdateData",
    "ThesisUpdateRequest",
    "Token",
    "TokenRefresh",
    "TokenRefreshResponse",
    "UserConfigCreateData",
    "UserConfigResponse",
    "UserConfigUpdateData",
    "UserConfigUpdateRequest",
    "UserCreateData",
    "UserCreateRequest",
    "UserLogin",
    "UserResponse",
]

# 重建包含前向引用的模型
Token.model_rebuild()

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
    ThesisMistake,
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
    MetadataExtraction,
    Reference,
    ReferenceResponse,
    ReferencesExtraction,
    Thesis,
    ThesisCreateData,
    ThesisCreateRequest,
    ThesisExtraction,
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
    # AnalysisTask
    "AnalysisTaskCreateData",
    "AnalysisTaskResult",
    "AnalysisTaskStatus",
    "AnalysisTaskUpdateData",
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
    "MetadataExtraction",
    # Auth
    "PasswordReset",
    "PasswordResetConfirm",
    "Reference",
    "ReferenceResponse",
    "ReferencesExtraction",
    # Rules
    "Rule",
    "Thesis",
    "ThesisAnalysisTaskResult",
    "ThesisCreateData",
    "ThesisCreateRequest",
    "ThesisExtraction",
    "ThesisMetadata",
    "ThesisMetadataResponse",
    "ThesisMetadataUpdateData",
    "ThesisMetadataUpdateRequest",
    "ThesisMistake",
    "ThesisResponse",
    "ThesisSettings",
    "ThesisSettingsResponse",
    "ThesisSettingsUpdateData",
    "ThesisSettingsUpdateRequest",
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

# 重建包含前向引用的模型
Token.model_rebuild()

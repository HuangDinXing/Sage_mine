"""User-related models."""

from .affiliation import (
    AffiliationCreateData,
    AffiliationResponse,
    AffiliationUpdateData,
    AffiliationUpdateRequest,
)
from .user import UserCreateData, UserCreateRequest, UserLogin, UserResponse
from .user_config import (
    Language,
    ReviewerMode,
    Rule,
    UserConfigCreateData,
    UserConfigResponse,
    UserConfigUpdateData,
    UserConfigUpdateRequest,
)

__all__ = [
    # Affiliation models
    "AffiliationCreateData",
    "AffiliationResponse",
    "AffiliationUpdateData",
    "AffiliationUpdateRequest",
    # UserConfig models
    "Language",
    "ReviewerMode",
    "Rule",
    "UserConfigCreateData",
    "UserConfigResponse",
    "UserConfigUpdateData",
    "UserConfigUpdateRequest",
    # User models
    "UserCreateData",
    "UserCreateRequest",
    "UserLogin",
    "UserResponse",
]

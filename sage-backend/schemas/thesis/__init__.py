"""Thesis-related models unified import."""

# Import models in dependency order to resolve circular imports
# Resolve forward reference for ReviewTaskResult
from schemas.review_task import ReviewTaskResult

from .author import Author, AuthorResponse
from .keyword import Keyword, KeywordResponse
from .metadata import (
    ThesisMetadata,
    ThesisMetadataResponse,
    ThesisMetadataUpdateData,
    ThesisMetadataUpdateRequest,
)
from .reference import Reference, ReferenceResponse
from .settings import (
    ThesisSettings,
    ThesisSettingsResponse,
    ThesisSettingsUpdateData,
    ThesisSettingsUpdateRequest,
)

# Import main thesis model last as it depends on the above models
from .thesis import (
    Thesis,
    ThesisCreateData,
    ThesisCreateRequest,
    ThesisResponse,
    ThesisUpdateData,
    ThesisUpdateRequest,
)

ThesisResponse.model_rebuild()

__all__ = [
    "Author",
    "AuthorResponse",
    "Keyword",
    "KeywordResponse",
    "Reference",
    "ReferenceResponse",
    "ReviewTaskResult",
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
]

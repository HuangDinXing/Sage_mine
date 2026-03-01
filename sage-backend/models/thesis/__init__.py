"""Thesis-related models unified import."""

# Import models in dependency order to resolve circular imports
# Resolve forward reference for AnalysisTaskResult
from models.analysis_task import AnalysisTaskResult

from .author import Author, AuthorResponse
from .extraction import MetadataExtraction, ReferencesExtraction, ThesisExtraction
from .format import (
    ThesisFormat,
    ThesisFormatResponse,
    ThesisFormatUpdateData,
    ThesisFormatUpdateRequest,
)
from .keyword import Keyword, KeywordResponse
from .reference import Reference, ReferenceResponse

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
    "AnalysisTaskResult",
    "Author",
    "AuthorResponse",
    "Keyword",
    "KeywordResponse",
    "MetadataExtraction",
    "Reference",
    "ReferenceResponse",
    "ReferencesExtraction",
    "Thesis",
    "ThesisCreateData",
    "ThesisCreateRequest",
    "ThesisExtraction",
    "ThesisFormat",
    "ThesisFormatResponse",
    "ThesisFormatUpdateData",
    "ThesisFormatUpdateRequest",
    "ThesisResponse",
    "ThesisUpdateData",
    "ThesisUpdateRequest",
]

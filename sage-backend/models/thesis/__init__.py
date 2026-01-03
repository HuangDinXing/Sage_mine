"""Thesis-related models unified import."""

# Import models in dependency order to resolve circular imports
# Resolve forward reference for AnalysisTaskResult
from models.analysis_task import AnalysisTaskResult

from .author import Author, AuthorBase, AuthorCreate, AuthorUpdate
from .format import (
    ThesisFormat,
    ThesisFormatBase,
    ThesisFormatCreate,
    ThesisFormatUpdate,
)
from .keyword import Keyword, KeywordBase, KeywordCreate, KeywordUpdate
from .reference import Reference, ReferenceBase, ReferenceCreate, ReferenceUpdate

# Import main thesis model last as it depends on the above models
from .thesis import (
    Thesis,
    ThesisBase,
    ThesisCreateData,
    ThesisCreateRequest,
    ThesisUpdateData,
    ThesisUpdateRequest,
)

Thesis.model_rebuild()

__all__ = [
    "AnalysisTaskResult",
    "Author",
    "AuthorBase",
    "AuthorCreate",
    "AuthorUpdate",
    "Keyword",
    "KeywordBase",
    "KeywordCreate",
    "KeywordUpdate",
    "Reference",
    "ReferenceBase",
    "ReferenceCreate",
    "ReferenceUpdate",
    "Thesis",
    "ThesisBase",
    "ThesisCreateData",
    "ThesisCreateRequest",
    "ThesisFormat",
    "ThesisFormatBase",
    "ThesisFormatCreate",
    "ThesisFormatUpdate",
    "ThesisUpdateData",
    "ThesisUpdateRequest",
]

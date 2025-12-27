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
from .thesis import Thesis, ThesisBase, ThesisCreate, ThesisUpdate

Thesis.model_rebuild()

__all__ = [
    # Author-related
    "Author",
    "AuthorBase",
    "AuthorCreate",
    "AuthorUpdate",
    # Keyword-related
    "Keyword",
    "KeywordBase",
    "KeywordCreate",
    "KeywordUpdate",
    # Reference-related
    "Reference",
    "ReferenceBase",
    "ReferenceCreate",
    "ReferenceUpdate",
    # Main thesis models
    "Thesis",
    "ThesisBase",
    "ThesisCreate",
    # Format-related
    "ThesisFormat",
    "ThesisFormatBase",
    "ThesisFormatCreate",
    "ThesisFormatUpdate",
    "ThesisUpdate",
]

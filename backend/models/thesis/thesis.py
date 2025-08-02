"""Main thesis models."""

from __future__ import annotations

import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .author import Author, AuthorBase
from .format import ThesisFormat
from .keyword import Keyword, KeywordBase
from .reference import Reference, ReferenceBase


class ThesisBase(BaseModel):
    title: str = Field(..., min_length=1, description="Thesis title")
    content: Optional[str] = Field(
        None, description="Thesis content in Markdown format"
    )
    authors: List[AuthorBase] = Field(
        default_factory=list, description="List of authors"
    )
    keywords: List[KeywordBase] = Field(
        default_factory=list, description="List of keywords"
    )
    references: List[ReferenceBase] = Field(
        default_factory=list, description="List of references"
    )


class ThesisCreate(ThesisBase):
    pass


class ThesisUpdate(ThesisBase):
    pass


class Thesis(ThesisBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    pdf_path: Optional[str] = Field(None, description="PDF file path")
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

    # Related models
    authors: List[Author] = Field(default_factory=list, description="List of authors")
    keywords: List[Keyword] = Field(
        default_factory=list, description="List of keywords"
    )
    references: List[Reference] = Field(
        default_factory=list, description="List of references"
    )
    format_settings: Optional[ThesisFormat] = Field(None, description="Format settings")

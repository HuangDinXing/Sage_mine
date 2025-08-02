"""Main thesis models."""

from __future__ import annotations

import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .author import Author, AuthorCreate, AuthorUpdate
from .format import ThesisFormat
from .keyword import Keyword, KeywordCreate, KeywordUpdate
from .reference import Reference, ReferenceCreate, ReferenceUpdate


class ThesisBase(BaseModel):
    title: str = Field(..., min_length=1, description="Thesis title")
    content: Optional[str] = Field(
        None, description="Thesis content in Markdown format"
    )


class ThesisCreate(ThesisBase):
    authors: List[AuthorCreate] = Field(
        default_factory=list, description="List of authors"
    )
    keywords: List[KeywordCreate] = Field(
        default_factory=list, description="List of keywords"
    )
    references: List[ReferenceCreate] = Field(
        default_factory=list, description="List of references"
    )


class ThesisUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, description="Thesis title")
    content: Optional[str] = Field(None, description="Thesis content")
    authors: Optional[List[AuthorUpdate]] = Field(None, description="List of authors")
    keywords: Optional[List[KeywordUpdate]] = Field(
        None, description="List of keywords"
    )
    references: Optional[List[ReferenceUpdate]] = Field(
        None, description="List of references"
    )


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

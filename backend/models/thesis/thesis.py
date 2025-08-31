"""Main thesis models."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .author import Author, AuthorBase
from .format import ThesisFormat
from .keyword import Keyword, KeywordBase
from .reference import Reference, ReferenceBase


class ThesisBase(BaseModel):
    title: str = Field(..., min_length=1, description="Thesis title")
    content: str | None = Field(
        None,
        description="Thesis content in Markdown format",
    )
    authors: list[AuthorBase] = Field(
        default_factory=list,
        description="List of authors",
    )
    keywords: list[KeywordBase] = Field(
        default_factory=list,
        description="List of keywords",
    )
    references: list[ReferenceBase] = Field(
        default_factory=list,
        description="List of references",
    )


class ThesisCreate(ThesisBase):
    pass


class ThesisUpdate(ThesisBase):
    pass


class Thesis(ThesisBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    pdf_path: str | None = Field(None, description="PDF file path")
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None

    # Related models
    authors: list[Author] = Field(default_factory=list, description="List of authors")
    keywords: list[Keyword] = Field(
        default_factory=list,
        description="List of keywords",
    )
    references: list[Reference] = Field(
        default_factory=list,
        description="List of references",
    )
    format_settings: ThesisFormat | None = Field(None, description="Format settings")

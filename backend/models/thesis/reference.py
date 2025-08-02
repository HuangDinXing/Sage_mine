"""Reference-related models."""

import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReferenceBase(BaseModel):
    entry_type: str = Field(
        ...,
        min_length=1,
        description="Reference type (article, book, inproceedings, etc.)",
    )
    cite_key: str = Field(..., min_length=1, description="Citation key for referencing")
    title: Optional[str] = Field(None, description="Reference title")
    author: Optional[str] = Field(None, description="Author names, comma-separated")
    year: Optional[int] = Field(None, description="Publication year")
    journal: Optional[str] = Field(None, description="Journal or conference name")
    volume: Optional[str] = Field(None, description="Journal volume")
    number: Optional[str] = Field(None, description="Journal issue number")
    pages: Optional[str] = Field(None, description="Page range")
    publisher: Optional[str] = Field(None, description="Publisher name")
    booktitle: Optional[str] = Field(None, description="Book or conference title")
    url: Optional[str] = Field(None, description="URL link")
    note: Optional[str] = Field(None, description="Additional notes")


class ReferenceCreate(ReferenceBase):
    pass


class ReferenceUpdate(BaseModel):
    entry_type: Optional[str] = Field(None, min_length=1, description="Reference type")
    cite_key: Optional[str] = Field(None, min_length=1, description="Citation key")
    title: Optional[str] = Field(None, description="Title")
    author: Optional[str] = Field(None, description="Author")
    year: Optional[int] = Field(None, description="Year")
    journal: Optional[str] = Field(None, description="Journal")
    volume: Optional[str] = Field(None, description="Volume")
    number: Optional[str] = Field(None, description="Number")
    pages: Optional[str] = Field(None, description="Pages")
    publisher: Optional[str] = Field(None, description="Publisher")
    booktitle: Optional[str] = Field(None, description="Book title")
    url: Optional[str] = Field(None, description="URL")
    note: Optional[str] = Field(None, description="Note")


class Reference(ReferenceBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thesis_id: UUID
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

"""Reference-related models."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReferenceBase(BaseModel):
    entry_type: str = Field(
        ...,
        min_length=1,
        description="Reference type (article, book, inproceedings, etc.)",
    )
    cite_key: str = Field(..., min_length=1, description="Citation key for referencing")
    title: str | None = Field(None, description="Reference title")
    author: str | None = Field(None, description="Author names, comma-separated")
    year: int | None = Field(None, description="Publication year")
    journal: str | None = Field(None, description="Journal or conference name")
    volume: str | None = Field(None, description="Journal volume")
    number: str | None = Field(None, description="Journal issue number")
    pages: str | None = Field(None, description="Page range")
    publisher: str | None = Field(None, description="Publisher name")
    booktitle: str | None = Field(None, description="Book or conference title")
    url: str | None = Field(None, description="URL link")
    note: str | None = Field(None, description="Additional notes")


class ReferenceCreate(ReferenceBase):
    pass


class ReferenceUpdate(ReferenceBase):
    pass


class Reference(ReferenceBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thesis_id: UUID
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None

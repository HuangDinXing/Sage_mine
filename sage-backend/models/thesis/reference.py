"""Reference-related models."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Reference(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    entry_type: str = Field(
        ...,
        min_length=1,
        description="Reference type (article, book, inproceedings, etc.)",
    )
    cite_key: str = Field(..., min_length=1, description="Citation key for referencing")
    title: str | None = Field(default=None, description="Reference title")
    author: str | None = Field(
        default=None,
        description="Author names, comma-separated",
    )
    year: int | None = Field(default=None, description="Publication year")
    journal: str | None = Field(default=None, description="Journal or conference name")
    volume: str | None = Field(default=None, description="Journal volume")
    number: str | None = Field(default=None, description="Journal issue number")
    pages: str | None = Field(default=None, description="Page range")
    publisher: str | None = Field(default=None, description="Publisher name")
    booktitle: str | None = Field(default=None, description="Book or conference title")
    url: str | None = Field(default=None, description="URL link")
    note: str | None = Field(default=None, description="Additional notes")


class ReferenceResponse(Reference):
    id: UUID
    thesis_id: UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime

"""Keyword-related models."""

import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class KeywordBase(BaseModel):
    name: str = Field(..., min_length=1, description="Keyword or topic term")


class KeywordCreate(KeywordBase):
    pass


class KeywordUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, description="Keyword name")


class Keyword(KeywordBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thesis_id: UUID
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

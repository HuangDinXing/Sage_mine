"""Keyword-related models."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Keyword(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., min_length=1)


class KeywordResponse(Keyword):
    id: UUID
    thesis_id: UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime

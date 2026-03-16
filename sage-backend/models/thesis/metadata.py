"""Thesis metadata models (academic/cover page information)."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ThesisMetadata(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    advisor: str = Field(default="")
    doi: str = Field(default="")
    defense_year: str = Field(default="")
    defense_month: str = Field(default="")
    defense_day: str = Field(default="")


class ThesisMetadataUpdateRequest(ThesisMetadata):
    pass


class ThesisMetadataUpdateData(ThesisMetadata):
    thesis_id: UUID


class ThesisMetadataResponse(ThesisMetadata):
    id: UUID
    thesis_id: UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime

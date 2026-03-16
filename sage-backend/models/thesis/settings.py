"""Thesis settings models."""

import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ThesisSettings(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    template_name: Literal["thesis", "conference"] = Field(default="thesis")
    csl_style: Literal["ieee", "nature", "apa-numeric"] = Field(default="ieee")
    language: Literal["en", "zh-TW"] = Field(default="zh-TW")


class ThesisSettingsUpdateRequest(ThesisSettings):
    pass


class ThesisSettingsUpdateData(ThesisSettings):
    thesis_id: UUID


class ThesisSettingsResponse(ThesisSettings):
    id: UUID
    thesis_id: UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime

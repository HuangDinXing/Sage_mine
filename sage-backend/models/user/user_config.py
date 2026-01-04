"""User configuration models."""

import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Language(str, Enum):
    EN = "en"
    ZH_TW = "zh-TW"


class Rule(BaseModel):
    name: str
    description: str
    additional: str | None = None


class ApiKeyUpdateRequest(BaseModel):
    api_key: str = Field(..., min_length=1, description="User's API key")


class UserConfigUpdateRequest(BaseModel):
    language: Language = Field(
        ...,
        description="Preferred language (en, zh-TW)",
    )

    custom_rules: list[Rule] | None = Field(
        None,
        description="User-provided custom rules as list of Rule objects",
    )


class UserConfigCreateData(BaseModel):
    user_id: UUID
    language: Language


class UserConfigUpdateData(BaseModel):
    config_id: UUID
    language: Language
    custom_rules: str | None = None


class UserConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    has_api_key: bool = Field(..., description="Whether user has configured API key")
    language: Language = Field(..., description="User's preferred language")
    custom_rules: list[Rule] | None = Field(
        None,
        description="User's custom rules as list of Rule objects",
    )
    created_at: datetime.datetime
    updated_at: datetime.datetime

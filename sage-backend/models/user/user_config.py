"""User configuration models."""

import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Language(str, Enum):
    EN = "en"
    ZH_TW = "zh-TW"


class Rule(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    description: str
    additional: str | None = None


class ApiKeyUpdateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    api_key: str = Field(..., min_length=1, description="User's API key")


class UserConfigUpdateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    language: Language = Field(
        ...,
        description="Preferred language (en, zh-TW)",
    )

    custom_rules: list[Rule] | None = Field(
        None,
        description="User-provided custom rules as list of Rule objects",
    )


class UserConfigCreateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    language: Language


class UserConfigUpdateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    config_id: UUID
    language: Language
    custom_rules: str | None = None


class UserConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    has_api_key: bool = Field(
        ...,
        description="Whether user has configured API key",
        alias="api_key",
    )
    language: Language = Field(..., description="User's preferred language")
    custom_rules: list[Rule] | None = Field(
        None,
        description="User's custom rules as list of Rule objects",
    )
    created_at: datetime.datetime
    updated_at: datetime.datetime

    @field_validator("custom_rules", mode="before")
    @classmethod
    def parse_custom_rules(cls, value: Any) -> list[Rule] | None:
        if value is None:
            return None

        if isinstance(value, list):
            return value

        if isinstance(value, str):
            if value.strip() == "":
                return None

            from agents.mistakes_analysis.rule_parser import (  # noqa: PLC0415
                parse_rules_from_string,
            )

            parsed = parse_rules_from_string(value)
            return [
                Rule(name=r.name, description=r.description, additional=r.additional)
                for r in parsed
            ]

        msg = f"custom_rules must be str, list[Rule], or None, got {type(value)}"
        raise ValueError(msg)

    @field_validator("has_api_key", mode="before")
    @classmethod
    def parse_has_api_key(cls, value: Any) -> bool:
        if isinstance(value, bool):
            return value

        if value is None:
            return False

        return not (isinstance(value, str) and value.strip() == "")

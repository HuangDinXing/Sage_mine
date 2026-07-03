import datetime
import re
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from schemas.provider import (
    GoogleProviderConfig,
    LLMProvider,
    OllamaProviderConfig,
    OpenAIProviderConfig,
    ProviderConfig,
)


class Language(str, Enum):
    EN = "en"
    ZH_TW = "zh-TW"


class ReviewerMode(str, Enum):
    # exp is an experimental reviewer variant whose internals change over
    # time; see agents/review/reviewer.py for the current behavior.
    STABLE = "stable"
    EXP = "exp"


class ConversionMode(str, Enum):
    DOCLING = "docling"
    MARKER = "marker"
    # MinerU quality presets, low to high: pipeline (CPU-friendly CV route),
    # vlm (hybrid effort=medium), vlm-high (hybrid effort=high + chart analysis).
    MINERU_PIPELINE = "mineru-pipeline"
    MINERU_VLM = "mineru-vlm"
    MINERU_VLM_HIGH = "mineru-vlm-high"


# Tags reserved by the <rule> serialization format (agents/review/rule_parser);
# fields containing them would corrupt the serialize/parse round-trip.
_RESERVED_RULE_TAGS = re.compile(r"</?(?:rule|name|description)>", re.IGNORECASE)


class Rule(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    description: str
    additional: str | None = None

    @field_validator("name", "description", "additional")
    @classmethod
    def forbid_reserved_tags(cls, v: str | None) -> str | None:
        if v is not None and (match := _RESERVED_RULE_TAGS.search(v)):
            msg = f"Rule fields must not contain the reserved tag '{match.group(0)}'"
            raise ValueError(msg)
        return v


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

    provider_config: ProviderConfig = Field(
        ...,
        description="LLM provider configuration",
    )

    conversion_mode: ConversionMode = Field(
        ConversionMode.MINERU_PIPELINE,
        description=(
            "File conversion backend (docling, marker, mineru-pipeline, "
            "mineru-vlm, mineru-vlm-high). Only applies to PDF files; DOCX "
            "always uses docling."
        ),
    )

    reviewer_mode: ReviewerMode = Field(
        ReviewerMode.STABLE,
        description=(
            "Reviewer version: stable or exp (experimental, behavior may "
            "change)."
        ),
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
    provider_config: dict[str, Any]
    conversion_mode: ConversionMode = ConversionMode.MINERU_PIPELINE
    reviewer_mode: ReviewerMode = ReviewerMode.STABLE


class UserConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    language: Language = Field(..., description="User's preferred language")
    custom_rules: list[Rule] | None = Field(
        None,
        description="User's custom rules as list of Rule objects",
    )
    provider_config: ProviderConfig | None = Field(
        None,
        description="LLM provider configuration",
    )
    conversion_mode: ConversionMode = Field(
        ConversionMode.MINERU_PIPELINE,
        description=(
            "File conversion backend (docling, marker, mineru-pipeline, "
            "mineru-vlm, mineru-vlm-high)"
        ),
    )
    reviewer_mode: ReviewerMode = Field(
        ReviewerMode.STABLE,
        description="Reviewer version (stable, exp)",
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

            from agents.review.rule_parser import (  # noqa: PLC0415
                parse_rules_from_string,
            )

            parsed = parse_rules_from_string(value)
            return [
                Rule(name=r.name, description=r.description, additional=r.additional)
                for r in parsed
            ]

        msg = f"custom_rules must be str, list[Rule], or None, got {type(value)}"
        raise ValueError(msg)

    @field_validator("provider_config", mode="before")
    @classmethod
    def parse_provider_config_field(cls, value: Any) -> ProviderConfig | None:
        if isinstance(
            value,
            (GoogleProviderConfig, OpenAIProviderConfig, OllamaProviderConfig),
        ):
            return value

        if isinstance(value, dict):
            return cls.parse_provider_config(value)

        return None

    @classmethod
    def parse_provider_config(
        cls,
        data: dict[str, Any] | None,
    ) -> ProviderConfig | None:
        if data is None:
            return None

        provider = data.get("provider")
        if provider is None:
            msg = "Provider config must include 'provider' field"
            raise ValueError(msg)

        config_map: dict[
            LLMProvider,
            type[GoogleProviderConfig | OpenAIProviderConfig | OllamaProviderConfig],
        ] = {
            LLMProvider.GOOGLE: GoogleProviderConfig,
            LLMProvider.OPENAI: OpenAIProviderConfig,
            LLMProvider.OLLAMA: OllamaProviderConfig,
        }

        config_class = config_map.get(provider)
        if config_class is None:
            msg = f"Unknown provider: {provider}"
            raise ValueError(msg)

        return config_class.model_validate(data)

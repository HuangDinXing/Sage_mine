"""Thesis format-related models."""

import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ThesisFormatBase(BaseModel):
    template_name: Literal["thesis", "conference"] = Field(
        default="thesis",
        description="Template name (thesis/conference)",
    )
    csl_style: str = Field(
        default="ieee",
        description="CSL style (ieee/nature/apa-numeric)",
    )
    figure_caption_prefix: str = Field(
        default="Figure",
        description="Figure caption prefix",
    )
    table_caption_prefix: str = Field(
        default="Table",
        description="Table caption prefix",
    )
    equation_prefix: str = Field(default="Equation", description="Equation prefix")


class ThesisFormatCreate(ThesisFormatBase):
    pass


class ThesisFormatUpdate(BaseModel):
    template_name: str | None = Field(
        None,
        description="Template name (thesis/conference)",
    )
    csl_style: str | None = Field(
        None,
        description="CSL style (ieee/nature/apa-numeric)",
    )
    figure_caption_prefix: str | None = Field(
        None,
        description="Figure caption prefix",
    )
    table_caption_prefix: str | None = Field(
        None,
        description="Table caption prefix",
    )
    equation_prefix: str | None = Field(None, description="Equation prefix")


class ThesisFormat(ThesisFormatBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thesis_id: UUID
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None

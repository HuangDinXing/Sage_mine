"""Thesis format-related models."""

import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ThesisFormat(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    template_name: Literal["thesis", "conference"] = Field(default="thesis")
    csl_style: Literal["ieee", "nature", "apa-numeric"] = Field(default="ieee")
    figure_caption_prefix: str = Field(default="Figure", min_length=1)
    table_caption_prefix: str = Field(default="Table", min_length=1)
    equation_prefix: str = Field(default="Equation", min_length=1)


class ThesisFormatUpdateRequest(ThesisFormat):
    pass


class ThesisFormatUpdateData(ThesisFormat):
    thesis_id: UUID


class ThesisFormatResponse(ThesisFormat):
    id: UUID
    thesis_id: UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime

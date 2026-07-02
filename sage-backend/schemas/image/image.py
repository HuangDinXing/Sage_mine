"""Image models."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Image(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    alt: str = Field(..., min_length=1, max_length=2000)


class ImageCreateRequest(Image):
    thesis_id: UUID


class ImageCreateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    alt: str
    path: str
    thesis_id: UUID


class ImageUpdateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    alt: str = Field(..., min_length=1, max_length=2000)


class ImageUpdateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    image_id: UUID
    alt: str


class ImageResponse(Image):
    id: UUID
    url: str = Field(..., validation_alias="path")
    thesis_id: UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime

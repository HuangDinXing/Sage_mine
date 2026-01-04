"""Image models."""

import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Image(BaseModel):
    alt: str = Field(..., min_length=1, max_length=255)


class ImageCreateRequest(Image):
    thesis_id: UUID


class ImageCreateData(BaseModel):
    alt: str
    path: str
    thesis_id: UUID


class ImageUpdateRequest(BaseModel):
    alt: str = Field(..., min_length=1, max_length=255)


class ImageUpdateData(BaseModel):
    image_id: UUID
    alt: str


class ImageResponse(Image):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    url: str
    thesis_id: UUID
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None

"""Author-related models."""

import datetime
from uuid import UUID

from email_validator import validate_email as ev_validate
from pydantic import BaseModel, ConfigDict, Field, field_validator


class Author(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., min_length=1)
    email: str | None = Field(default="")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str | None) -> str:
        if v is None or v.strip() == "":
            return ""

        if v:
            ev_validate(v, check_deliverability=False)

        return v


class AuthorResponse(Author):
    id: UUID
    thesis_id: UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime

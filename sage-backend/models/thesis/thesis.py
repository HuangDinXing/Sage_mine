"""Main thesis models."""

import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .author import Author, AuthorResponse
from .metadata import ThesisMetadataResponse
from .settings import ThesisSettingsResponse
from .keyword import Keyword, KeywordResponse
from .reference import Reference, ReferenceResponse

if TYPE_CHECKING:
    from models.analysis_task import AnalysisTaskResult


class Thesis(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str = Field(..., min_length=1)
    content: str = Field(default="")
    abstract: str = Field(default="")
    acknowledgement: str = Field(default="")
    authors: list[Author] = Field(default_factory=list)
    keywords: list[Keyword] = Field(default_factory=list)
    references: list[Reference] = Field(default_factory=list)


class ThesisCreateRequest(Thesis):
    pass


class ThesisCreateData(ThesisCreateRequest):
    user_id: UUID


class ThesisUpdateRequest(Thesis):
    pass


class ThesisUpdateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    thesis_id: UUID
    title: str | None = Field(default=None, min_length=1)
    content: str | None = None
    abstract: str | None = None
    acknowledgement: str | None = None
    authors: list[Author] | None = None
    keywords: list[Keyword] | None = None
    references: list[Reference] | None = None
    pdf_path: str | None = None


class ThesisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str = Field(..., min_length=1)
    content: str = Field(default="")
    abstract: str = Field(default="")
    acknowledgement: str = Field(default="")
    pdf_path: str | None = None

    @field_validator("content", "abstract", "acknowledgement", mode="before")
    @classmethod
    def none_to_empty_string(cls, v: str | None) -> str:
        return v if v is not None else ""
    created_at: datetime.datetime
    updated_at: datetime.datetime

    authors: list[AuthorResponse] = Field(default_factory=list)
    keywords: list[KeywordResponse] = Field(default_factory=list)
    references: list[ReferenceResponse] = Field(default_factory=list)
    thesis_settings: ThesisSettingsResponse
    thesis_metadata: ThesisMetadataResponse | None = None
    analysis_task: "AnalysisTaskResult | None" = None

    @property
    def absolute_pdf_path(self) -> str | None:
        if not self.pdf_path:
            return None

        # Import here to avoid circular import at runtime
        from utils.file_util import FileUtil  # noqa: PLC0415

        return FileUtil.get_absolute_path(self.pdf_path)

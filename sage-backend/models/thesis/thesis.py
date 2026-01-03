"""Main thesis models."""

import datetime
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .author import Author, AuthorBase
from .format import ThesisFormat
from .keyword import Keyword, KeywordBase
from .reference import Reference, ReferenceBase

if TYPE_CHECKING:
    from models.analysis_task import AnalysisTaskResult


class ThesisBase(BaseModel):
    title: str = Field(..., min_length=1, description="Thesis title")
    content: str | None = Field(None, description="Thesis content in Markdown format")
    authors: Sequence[AuthorBase] = Field(
        default_factory=list,
        description="List of authors",
    )
    keywords: Sequence[KeywordBase] = Field(
        default_factory=list,
        description="List of keywords",
    )
    references: Sequence[ReferenceBase] = Field(
        default_factory=list,
        description="List of references",
    )


class ThesisCreateRequest(ThesisBase):
    pass


class ThesisCreateData(BaseModel):
    title: str
    user_id: UUID
    content: str | None = None
    authors_data: list[dict[str, Any]] | None = None
    keywords_data: list[dict[str, Any]] | None = None
    references_data: list[dict[str, Any]] | None = None
    format_settings_data: dict[str, Any] | None = None


class ThesisUpdateRequest(ThesisBase):
    pass


class ThesisUpdateData(BaseModel):
    thesis_id: UUID
    title: str | None = None
    content: str | None = None
    pdf_path: str | None = None
    authors_data: list[dict[str, Any]] | None = None
    keywords_data: list[dict[str, Any]] | None = None
    references_data: list[dict[str, Any]] | None = None


class Thesis(ThesisBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    pdf_path: str | None = Field(None, description="PDF file path")
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None

    # Related models
    authors: list[Author] = Field(default_factory=list, description="List of authors")
    keywords: list[Keyword] = Field(
        default_factory=list,
        description="List of keywords",
    )
    references: list[Reference] = Field(
        default_factory=list,
        description="List of references",
    )
    format_settings: ThesisFormat = Field(description="Format settings")
    analysis_task: "AnalysisTaskResult | None" = Field(
        None,
        description="Analysis task result if exists",
    )

    @property
    def absolute_pdf_path(self) -> str | None:
        """Get the absolute path to the PDF file."""
        if not self.pdf_path:
            return None

        # Import here to avoid circular import at runtime
        from utils.file_util import FileUtil  # noqa: PLC0415

        return FileUtil.get_absolute_path(self.pdf_path)

"""Main thesis models."""

import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .author import Author, AuthorResponse
from .keyword import Keyword, KeywordResponse
from .metadata import ThesisMetadataResponse
from .reference import Reference, ReferenceResponse
from .settings import ThesisSettingsResponse

if TYPE_CHECKING:
    from schemas.review_task import ReviewTaskResult


class Thesis(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str = Field(..., min_length=1)
    content: str = Field(default="")
    abstract: str = Field(default="")
    acknowledgement: str = Field(default="")
    pdf_path: str | None = None
    authors: list[Author] = Field(default_factory=list)
    keywords: list[Keyword] = Field(default_factory=list)
    references: list[Reference] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_no_duplicates(self) -> "Thesis":
        errors: list[str] = []

        author_names = [a.name.strip().lower() for a in self.authors if a.name.strip()]
        author_emails = [a.email for a in self.authors if a.email]
        keyword_names = [
            k.name.strip().lower() for k in self.keywords if k.name.strip()
        ]
        cite_keys = [r.cite_key for r in self.references]

        errors.extend(
            f"Author name '{n}' is duplicated"
            for n in {n for n in author_names if author_names.count(n) > 1}
        )
        errors.extend(
            f"Author email '{e}' is duplicated"
            for e in {e for e in author_emails if author_emails.count(e) > 1}
        )
        errors.extend(
            f"Keyword '{n}' is duplicated"
            for n in {n for n in keyword_names if keyword_names.count(n) > 1}
        )
        errors.extend(
            f"Reference cite_key '{k}' is duplicated"
            for k in {k for k in cite_keys if cite_keys.count(k) > 1}
        )

        if errors:
            msg = f"Validation errors: {'; '.join(errors)}"
            raise ValueError(msg)

        return self


class ThesisCreateRequest(Thesis):
    pass


class ThesisCreateData(ThesisCreateRequest):
    user_id: UUID


class ThesisUpdateRequest(BaseModel):
    """Partial update payload from clients.

    Deliberately excludes pdf_path: it is owned by the export flow and must
    not be writable through the generic save endpoint, otherwise a stale
    client state can point the thesis at an already-deleted PDF file.
    """

    title: str | None = Field(default=None, min_length=1)
    content: str | None = None
    abstract: str | None = None
    acknowledgement: str | None = None
    authors: list[Author] | None = None
    keywords: list[Keyword] | None = None
    references: list[Reference] | None = None

    @model_validator(mode="after")
    def validate_no_duplicates(self) -> "ThesisUpdateRequest":
        errors: list[str] = []

        authors = self.authors or []
        keywords = self.keywords or []
        references = self.references or []

        author_names = [a.name.strip().lower() for a in authors if a.name.strip()]
        author_emails = [a.email for a in authors if a.email]
        keyword_names = [k.name.strip().lower() for k in keywords if k.name.strip()]
        cite_keys = [r.cite_key for r in references]

        errors.extend(
            f"Author name '{n}' is duplicated"
            for n in {n for n in author_names if author_names.count(n) > 1}
        )
        errors.extend(
            f"Author email '{e}' is duplicated"
            for e in {e for e in author_emails if author_emails.count(e) > 1}
        )
        errors.extend(
            f"Keyword '{n}' is duplicated"
            for n in {n for n in keyword_names if keyword_names.count(n) > 1}
        )
        errors.extend(
            f"Reference cite_key '{k}' is duplicated"
            for k in {k for k in cite_keys if cite_keys.count(k) > 1}
        )

        if errors:
            msg = f"Validation errors: {'; '.join(errors)}"
            raise ValueError(msg)

        return self


class ThesisUpdateData(ThesisUpdateRequest):
    thesis_id: UUID
    # Only set by server-side flows (export / docx upload), never by clients.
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
    review_task: "ReviewTaskResult | None" = None

    @property
    def absolute_pdf_path(self) -> str | None:
        if not self.pdf_path:
            return None

        # Import here to avoid circular import at runtime
        from utils.file_util import FileUtil  # noqa: PLC0415

        return FileUtil.get_absolute_path(self.pdf_path)

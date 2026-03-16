from datetime import UTC, datetime
from typing import Any, ClassVar, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    TypeDecorator,
    event,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.engine.interfaces import Dialect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import TypeEngine


def utcnow() -> datetime:
    """Return current UTC time with timezone info."""
    return datetime.now(UTC)


class GUID(TypeDecorator[UUID]):
    """Platform-independent GUID type.

    Uses PostgreSQL's UUID type when available, otherwise uses
    CHAR(36), storing as stringified hex values.
    """

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID())
        return dialect.type_descriptor(String(36))

    def process_bind_param(
        self,
        value: UUID | str | None,
        _dialect: Dialect,
    ) -> str | None:
        if value is None:
            return value
        if isinstance(value, UUID):
            return str(value)
        return str(UUID(value))

    def process_result_value(
        self,
        value: str | UUID | None,
        _dialect: Dialect,
    ) -> UUID | None:
        if value is None:
            return value
        if isinstance(value, UUID):
            return value
        return UUID(value)


class Base(DeclarativeBase):
    type_annotation_map: ClassVar[dict[type, type]] = {
        UUID: GUID,
    }


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False,
        index=True,
    )
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships for multi-tenant isolation
    theses: Mapped[list["Thesis"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    config: Mapped[Optional["UserConfig"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    affiliation: Mapped[Optional["Affiliation"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', username='{self.username}')>"


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="New Conversation",
    )
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="conversations")

    def __repr__(self) -> str:
        return (
            f"<Conversation(id={self.id}, "
            f"name='{self.name}', thesis_id={self.thesis_id})>"
        )


class Thesis(Base):
    __tablename__ = "theses"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String, nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    abstract: Mapped[str | None] = mapped_column(Text, nullable=True)
    acknowledgement: Mapped[str | None] = mapped_column(Text, nullable=True)
    pdf_path: Mapped[str | None] = mapped_column(String, nullable=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="theses")
    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    authors: Mapped[list["Author"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    keywords: Mapped[list["Keyword"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    references: Mapped[list["Reference"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    images: Mapped[list["Image"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    thesis_settings: Mapped[Optional["ThesisSettings"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
        uselist=False,
    )
    thesis_metadata: Mapped[Optional["ThesisMetadata"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
        uselist=False,
    )
    analysis_task: Mapped[Optional["AnalysisTask"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def __repr__(self) -> str:
        return f"<Thesis(id={self.id}, title='{self.title}', user_id={self.user_id})>"


class Author(Base):
    __tablename__ = "authors"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="authors")

    def __repr__(self) -> str:
        return f"<Author(id={self.id}, name='{self.name}', email='{self.email}')>"


class Keyword(Base):
    __tablename__ = "keywords"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="keywords")

    def __repr__(self) -> str:
        return f"<Keyword(id={self.id}, name='{self.name}')>"


class Reference(Base):
    __tablename__ = "references"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )

    # BibTeX 格式核心欄位 (適用於論文引用)
    entry_type: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )  # article, book, inproceedings, etc.
    cite_key: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    author: Mapped[str | None] = mapped_column(String, nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # 期刊論文欄位
    journal: Mapped[str | None] = mapped_column(String, nullable=True)
    volume: Mapped[str | None] = mapped_column(String, nullable=True)
    number: Mapped[str | None] = mapped_column(String, nullable=True)
    pages: Mapped[str | None] = mapped_column(String, nullable=True)

    # 書籍/會議論文欄位
    publisher: Mapped[str | None] = mapped_column(String, nullable=True)
    booktitle: Mapped[str | None] = mapped_column(String, nullable=True)

    # 補充資訊
    url: Mapped[str | None] = mapped_column(String, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="references")

    def __repr__(self) -> str:
        return (
            f"<Reference(id={self.id}, cite_key='{self.cite_key}', "
            f"entry_type='{self.entry_type}')>"
        )


class Image(Base):
    __tablename__ = "images"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    alt: Mapped[str] = mapped_column(String, nullable=False)
    path: Mapped[str] = mapped_column(String, nullable=False)  # File path for storage
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="images")

    def __repr__(self) -> str:
        return f"<Image(id={self.id}, alt='{self.alt}', path='{self.path}')>"


class AnalysisTask(Base):
    """Model for thesis analysis tasks."""

    __tablename__ = "analysis_tasks"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )  # pending, processing, completed, failed
    result: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="analysis_task")

    def __repr__(self) -> str:
        return f"<AnalysisTask(id={self.id}, status='{self.status}')>"


class ThesisSettings(Base):
    __tablename__ = "thesis_settings"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    template_name: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="thesis",
    )
    csl_style: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="ieee",
    )
    language: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="zh-TW",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="thesis_settings")

    def __repr__(self) -> str:
        return (
            f"<ThesisSettings(id={self.id}, thesis_id={self.thesis_id}, "
            f"template='{self.template_name}')>"
        )


class ThesisMetadata(Base):
    __tablename__ = "thesis_metadata"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    advisor: Mapped[str | None] = mapped_column(String, nullable=True)
    doi: Mapped[str | None] = mapped_column(String, nullable=True)
    defense_year: Mapped[str | None] = mapped_column(String, nullable=True)
    defense_month: Mapped[str | None] = mapped_column(String, nullable=True)
    defense_day: Mapped[str | None] = mapped_column(String, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="thesis_metadata")

    def __repr__(self) -> str:
        return (
            f"<ThesisMetadata(id={self.id}, thesis_id={self.thesis_id})>"
        )


LANGUAGE_CHOICES = ("en", "zh-TW")
DEFAULT_LANGUAGE = "zh-TW"


class UserConfig(Base):
    __tablename__ = "user_configs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    # User-provided custom rules (raw markdown content). Nullable means no custom
    # rules set and default rules should be used.
    custom_rules: Mapped[str | None] = mapped_column(Text, nullable=True)

    language: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default=DEFAULT_LANGUAGE,
    )

    provider_config: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
        default=None,
    )

    conversion_mode: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="docling",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    user: Mapped["User"] = relationship(back_populates="config")

    def __repr__(self) -> str:
        return f"<UserConfig(id={self.id}, user_id={self.user_id}, language={self.language})>"


class Affiliation(Base):
    __tablename__ = "affiliations"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    institution: Mapped[str] = mapped_column(String, nullable=False)
    college: Mapped[str] = mapped_column(String, nullable=False)
    department: Mapped[str] = mapped_column(String, nullable=False)
    student_id: Mapped[str | None] = mapped_column(String, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
    )

    user: Mapped["User"] = relationship(back_populates="affiliation")

    def __repr__(self) -> str:
        return (
            f"<Affiliation(id={self.id}, user_id={self.user_id}, "
            f"institution='{self.institution}')>"
        )


@event.listens_for(User, "init")
def _init_user(target: User, _args: tuple[Any, ...], _kwargs: dict[str, Any]) -> None:
    """Initialize a newly constructed User instance with a default UserConfig

    This runs when `User()` is called by application code. It will not run
    when instances are loaded from the database by the ORM loader.
    """
    # Only attach a config if one wasn't explicitly provided
    if getattr(target, "config", None) is None:
        target.config = UserConfig(language=DEFAULT_LANGUAGE)

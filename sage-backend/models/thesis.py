from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, utcnow

if TYPE_CHECKING:
    from models.author import Author
    from models.conversation import Conversation
    from models.image import Image
    from models.keyword import Keyword
    from models.reference import Reference
    from models.review_task import ReviewTask
    from models.thesis_metadata import ThesisMetadata
    from models.thesis_settings import ThesisSettings
    from models.user import User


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
    user: Mapped[User] = relationship(back_populates="theses")
    conversations: Mapped[list[Conversation]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    authors: Mapped[list[Author]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    keywords: Mapped[list[Keyword]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    references: Mapped[list[Reference]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    images: Mapped[list[Image]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    thesis_settings: Mapped[ThesisSettings | None] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
        uselist=False,
    )
    thesis_metadata: Mapped[ThesisMetadata | None] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
        uselist=False,
    )
    review_task: Mapped[ReviewTask | None] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def __repr__(self) -> str:
        return f"<Thesis(id={self.id}, title='{self.title}', user_id={self.user_id})>"

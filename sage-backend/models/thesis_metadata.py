from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, utcnow

if TYPE_CHECKING:
    from models.thesis import Thesis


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
    thesis: Mapped[Thesis] = relationship(back_populates="thesis_metadata")

    def __repr__(self) -> str:
        return (
            f"<ThesisMetadata(id={self.id}, thesis_id={self.thesis_id})>"
        )

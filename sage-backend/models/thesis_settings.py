from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, utcnow

if TYPE_CHECKING:
    from models.thesis import Thesis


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
    thesis: Mapped[Thesis] = relationship(back_populates="thesis_settings")

    def __repr__(self) -> str:
        return (
            f"<ThesisSettings(id={self.id}, thesis_id={self.thesis_id}, "
            f"template='{self.template_name}')>"
        )

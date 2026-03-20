from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, utcnow

if TYPE_CHECKING:
    from models.thesis import Thesis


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
    thesis: Mapped[Thesis] = relationship(back_populates="references")

    def __repr__(self) -> str:
        return (
            f"<Reference(id={self.id}, cite_key='{self.cite_key}', "
            f"entry_type='{self.entry_type}')>"
        )

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, utcnow

if TYPE_CHECKING:
    from models.user import User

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

    # Widened to 20 for the MinerU modes ("mineru-pipeline" is 15 chars).
    conversion_mode: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="mineru-pipeline",
    )

    # Review agent architecture: "stable" (text-agent relay) or "exp"
    # (lead agent reads text directly).
    reviewer_mode: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="stable",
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

    user: Mapped[User] = relationship(back_populates="config")

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, utcnow

if TYPE_CHECKING:
    from models.affiliation import Affiliation
    from models.thesis import Thesis
    from models.user_config import UserConfig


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
    theses: Mapped[list[Thesis]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    config: Mapped[UserConfig | None] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    affiliation: Mapped[Affiliation | None] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', username='{self.username}')>"


def _register_user_init_listener() -> None:
    """Register the User init event listener.

    This must be called after UserConfig is imported to avoid circular imports.
    """
    from models.user_config import DEFAULT_LANGUAGE, UserConfig  # noqa: PLC0415

    @event.listens_for(User, "init")
    def _init_user(target: User, _args: tuple[Any, ...], _kwargs: dict[str, Any]) -> None:
        """Initialize a newly constructed User instance with a default UserConfig."""
        if getattr(target, "config", None) is None:
            target.config = UserConfig(language=DEFAULT_LANGUAGE)

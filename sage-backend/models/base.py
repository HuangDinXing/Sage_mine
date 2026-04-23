from datetime import UTC, datetime
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import String, TypeDecorator
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.engine.interfaces import Dialect
from sqlalchemy.orm import DeclarativeBase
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

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from functools import cached_property
from typing import Any

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from utils.logging_config import get_logger

logger = get_logger(__name__)


class Database(ABC):
    @cached_property
    @abstractmethod
    def databse_url(self) -> URL: ...

    @cached_property
    @abstractmethod
    def connect_args(self) -> dict[str, Any]: ...

    @cached_property
    @abstractmethod
    def async_engine(self) -> AsyncEngine: ...

    @abstractmethod
    async def reset(self) -> bool: ...

    @abstractmethod
    async def migrate(self) -> bool: ...

    @cached_property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        return async_sessionmaker(
            bind=self.async_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=True,
            autocommit=False,
        )

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession]:
        session: AsyncSession = self.session_factory()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            try:
                await session.close()
            except Exception as e:
                logger.exception("database_session_close_failed", error=str(e))

    async def dispose(self) -> None:
        if not hasattr(self, "async_engine") or self.async_engine is None:
            logger.warning("database_engine_not_initialized")
            return

        try:
            await self.async_engine.dispose()
            logger.info("database_connections_disposed")
        except Exception as e:
            logger.exception("database_cleanup_failed", error=str(e))

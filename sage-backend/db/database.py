from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from functools import cached_property
from typing import Any

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from utils import logger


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

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession]:
        session_factory = async_sessionmaker(
            bind=self.async_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=True,
            autocommit=False,
        )

        session: AsyncSession = session_factory()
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
                logger.error("Error closing database session: %s", e)

    async def dispose(self) -> None:
        if not hasattr(self, "async_engine") or self.async_engine is None:
            logger.warning("Async engine is not initialized; nothing to dispose.")
            return

        try:
            await self.async_engine.dispose()
            logger.info("Database connections cleaned up successfully.")
        except Exception as e:
            logger.error("Error during database cleanup: %s", e)

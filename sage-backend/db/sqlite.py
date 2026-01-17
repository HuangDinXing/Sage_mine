from functools import cached_property

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import StaticPool

from db.database import Database
from models.db import Base
from utils.logging_config import get_logger

logger = get_logger(__name__)


class SqliteDatabase(Database):
    def __init__(self) -> None:
        super().__init__()

    @cached_property
    def databse_url(self) -> URL:
        return URL.create(
            drivername="sqlite+aiosqlite",
            database=":memory:",
        )

    @cached_property
    def connect_args(self) -> dict[str, bool]:
        return {"check_same_thread": False}

    @cached_property
    def async_engine(self) -> AsyncEngine:
        return create_async_engine(
            self.databse_url,
            connect_args=self.connect_args,
            echo=False,
            # Important: use StaticPool to keep the same in-memory database across connections
            poolclass=StaticPool,
        )

    async def reset(self) -> bool:
        try:
            logger.info("sqlite_database_reset_started")
            logger.debug("sqlite_dropping_recreating_tables")
            async with self.async_engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
                await conn.run_sync(Base.metadata.create_all)
        except Exception as e:
            logger.exception("sqlite_database_reset_failed", error=str(e))
            return False
        else:
            logger.info("sqlite_database_reset_completed")
            return True

    async def migrate(self) -> bool:
        try:
            logger.info("sqlite_database_migration_started")
            logger.debug("sqlite_creating_tables")
            async with self.async_engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        except Exception as e:
            logger.exception("sqlite_database_migration_failed", error=str(e))
            return False
        else:
            logger.info("sqlite_database_migration_completed")
            return True

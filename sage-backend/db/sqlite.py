from functools import cached_property

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import StaticPool

from db.database import Database
from models.db import Base
from utils import logger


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
            logger.info("Starting SQLite database reset...")
            logger.debug("Dropping and recreating all tables...")
            async with self.async_engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
                await conn.run_sync(Base.metadata.create_all)
        except Exception as e:
            logger.error("SQLite database reset failed: %s", e, exc_info=True)
            return False
        else:
            logger.info("SQLite database reset completed successfully")
            return True

    async def migrate(self) -> bool:
        try:
            logger.info("Starting SQLite database migration...")
            logger.debug("Creating all tables from metadata...")
            async with self.async_engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        except Exception as e:
            logger.error("SQLite database migration failed: %s", e, exc_info=True)
            return False
        else:
            logger.info("SQLite database migration completed successfully")
            return True

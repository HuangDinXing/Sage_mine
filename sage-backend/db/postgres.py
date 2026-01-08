import asyncio
from functools import cached_property
from pathlib import Path
from typing import Any

from alembic.config import Config
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from alembic import command
from db.database import Database
from utils import logger
from utils.config import Config as AppConfig


class PostgresDataBase(Database):
    def __init__(self, config: AppConfig):
        super().__init__()
        self._config = config

    @cached_property
    def databse_url(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self._config.db_user,
            password=self._config.db_password,
            host=self._config.db_host,
            port=int(self._config.db_port),
            database=self._config.db_name,
        )

    @cached_property
    def connect_args(self) -> dict[str, Any]:
        return {"server_settings": {"application_name": "thesis_app"}}

    @cached_property
    def async_engine(self) -> AsyncEngine:
        return create_async_engine(
            self.databse_url,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=3600,
            pool_timeout=30,
            echo=False,
        )

    def _get_alembic_url(self) -> str:
        sync_url = URL.create(
            drivername="postgresql+psycopg2",
            username=self._config.db_user,
            password=self._config.db_password,
            host=self._config.db_host,
            port=int(self._config.db_port),
            database=self._config.db_name,
        )
        return sync_url.render_as_string(hide_password=False)

    def _get_alembic_config(self) -> Config:
        alembic_ini_path = Path(__file__).parent.parent / "alembic.ini"
        alembic_cfg = Config(str(alembic_ini_path))
        alembic_cfg.set_main_option("sqlalchemy.url", self._get_alembic_url())
        return alembic_cfg

    async def reset(self) -> bool:
        try:
            logger.info("Starting PostgreSQL database reset...")
            alembic_cfg = self._get_alembic_config()

            # Run Alembic in executor to avoid blocking event loop
            loop = asyncio.get_running_loop()

            # Downgrade to base
            logger.debug("Running alembic downgrade base...")
            await loop.run_in_executor(None, command.downgrade, alembic_cfg, "base")

            # Upgrade to head
            logger.debug("Running alembic upgrade head...")
            await loop.run_in_executor(None, command.upgrade, alembic_cfg, "head")
        except Exception as e:
            logger.error("PostgreSQL database reset failed: %s", e, exc_info=True)
            return False
        else:
            logger.info("PostgreSQL database reset completed successfully")
            return True

    async def migrate(self) -> bool:
        try:
            logger.info("Starting PostgreSQL database migration...")
            alembic_cfg = self._get_alembic_config()

            # Run Alembic in executor to avoid blocking event loop
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, command.upgrade, alembic_cfg, "head")
        except Exception as e:
            logger.error("PostgreSQL database migration failed: %s", e, exc_info=True)
            return False
        else:
            logger.info("PostgreSQL database migration completed successfully")
            return True

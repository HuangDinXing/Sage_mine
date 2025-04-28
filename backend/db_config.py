from typing import AsyncGenerator

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from config.config import get_config
from models.db import Base

config = get_config()

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=config.DB_USER,
    password=config.DB_PASSWORD,
    host=config.DB_HOST,
    port=config.DB_PORT,
    database=config.DB_NAME,
)

DATABASE_DSN = f"dbname={config.DB_NAME} user={config.DB_USER} password={config.DB_PASSWORD} host={config.DB_HOST} port={config.DB_PORT}"

CONNECT_ARGS = {"prepare_threshold": 0, "autocommit": True}

async_engine = create_async_engine(DATABASE_URL)

AsyncSessionFactory = sessionmaker(
    bind=async_engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionFactory() as session:
        yield session


async def create_tables():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, checkfirst=True)

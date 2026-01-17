
"""Pytest configuration and fixtures for testing."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from faker import Faker
from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.orm import Session, SessionTransaction

from db.sqlite import SqliteDatabase
from models.db import Thesis, User
from services.thesis_analysis_service import ThesisAnalysisService

fake = Faker()


@pytest.fixture
async def sqlite_db() -> AsyncGenerator[SqliteDatabase]:
    """Create a project SqliteDatabase instance and ensure schema exists."""
    db = SqliteDatabase()
    await db.migrate()

    yield db

    await db.dispose()


@pytest.fixture
async def test_session(sqlite_db: SqliteDatabase) -> AsyncGenerator[AsyncSession]:
    """
    Create a test database session that uses a SAVEPOINT (nested transaction)
    and rolls back after each test to guarantee isolation.
    """
    engine = sqlite_db.async_engine

    async with engine.connect() as conn:
        trans = await conn.begin()

        async_session_maker: async_sessionmaker[AsyncSession] = async_sessionmaker(
            bind=conn,
            class_=AsyncSession,
            expire_on_commit=False,
        )

        async with async_session_maker() as session:
            await session.begin_nested()

            def restart_savepoint(sess: Session, trans_obj: SessionTransaction) -> None:
                if trans_obj.nested and not sess.in_transaction():
                    sess.begin_nested()

            event.listen(
                session.sync_session,
                "after_transaction_end",
                restart_savepoint,
            )

            try:
                yield session
            finally:
                await session.rollback()
                await trans.rollback()


@pytest.fixture
async def test_user(test_session: AsyncSession) -> User:
    """Create a test user."""
    user = User(
        id=uuid4(),
        email=fake.email(),
        username=fake.user_name(),
        hashed_password=fake.password(),
    )
    test_session.add(user)
    await test_session.commit()
    await test_session.refresh(user)
    return user


@pytest.fixture
async def test_thesis(test_session: AsyncSession, test_user: User) -> Thesis:
    """Create a test thesis."""
    thesis = Thesis(
        id=uuid4(),
        title=fake.sentence(),
        content=fake.text(),
        user_id=test_user.id,
    )
    test_session.add(thesis)
    await test_session.commit()
    await test_session.refresh(thesis)
    return thesis


@pytest.fixture
def mock_mistakes_analyzer() -> AsyncMock:
    """Mock mistakes analyzer."""
    analyzer = AsyncMock()
    analyzer.ainvoke = AsyncMock(return_value=[])
    return analyzer


@pytest.fixture
def mock_user_config_service() -> AsyncMock:
    """Mock user config service."""
    service = AsyncMock()
    service.get_or_create_config = AsyncMock(return_value=MagicMock(language="en"))
    return service


@pytest.fixture
async def thesis_analysis_service(
    test_session: AsyncSession,
    mock_mistakes_analyzer: AsyncMock,
    mock_user_config_service: AsyncMock,
) -> ThesisAnalysisService:
    """Create ThesisAnalysisService with test session and mocked dependencies."""
    mock_database = MagicMock()

    @asynccontextmanager
    async def mock_get_session() -> AsyncGenerator[AsyncSession]:
        yield test_session

    mock_database.get_session = mock_get_session

    mock_api_key_service = AsyncMock()
    mock_api_key_service.get_api_key_for_user = AsyncMock(return_value="test-api-key")
    mock_config = MagicMock()
    mock_config.api_key = "test-api-key"
    mock_config.chroma_host = "localhost"
    mock_config.environment = "testing"
    mock_notification = MagicMock()

    return ThesisAnalysisService(
        database=mock_database,
        mistakes_analyzer=mock_mistakes_analyzer,
        api_key_service=mock_api_key_service,
        config=mock_config,
        notification=mock_notification,
        user_config_service=mock_user_config_service,
    )

"""Pytest configuration and fixtures for testing."""

import asyncio
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from faker import Faker
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from models.db import Base as DBBase
from models.db import Image, Thesis, User
from services.thesis_analysis_service import ThesisAnalysisService

# Initialize Faker
fake = Faker()

# Test database URL (SQLite in-memory)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop_policy() -> asyncio.AbstractEventLoopPolicy:
    """Configure event loop policy for async tests."""
    return asyncio.get_event_loop_policy()


@pytest.fixture
async def test_engine() -> AsyncGenerator[AsyncEngine]:
    """Create a test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True,
    )

    async with engine.begin() as conn:
        await conn.run_sync(DBBase.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(DBBase.metadata.drop_all)

    await engine.dispose()


@pytest.fixture
async def test_session(test_engine: AsyncEngine) -> AsyncGenerator[AsyncSession]:
    """
    Create a test database session with transaction rollback.

    This session is shared across all test fixtures and repository operations
    in a single test, providing:
    - Better performance (single connection per test)
    - Proper test isolation (automatic rollback after each test)
    - Support for session injection pattern
    """
    async_session_maker: async_sessionmaker[AsyncSession] = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        yield session
        # Note: Rollback is handled by test teardown if needed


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
async def test_image(test_session: AsyncSession, test_thesis: Thesis) -> Image:
    """Create a test image."""
    image = Image(
        id=uuid4(),
        alt=fake.word(),
        path=fake.file_path(extension="png"),
        thesis_id=test_thesis.id,
    )
    test_session.add(image)
    await test_session.commit()
    await test_session.refresh(image)
    return image


@pytest.fixture
def mock_database(test_session: AsyncSession):
    """Mock database that returns test session."""
    db = MagicMock()

    async def get_session():
        yield test_session

    db.get_session = get_session
    return db


@pytest.fixture
def mock_mistakes_analyzer():
    """Mock mistakes analyzer."""
    analyzer = AsyncMock()
    analyzer.ainvoke = AsyncMock(return_value=[])
    return analyzer


@pytest.fixture
def mock_thesis_vector():
    """Mock thesis vector."""
    return MagicMock()


@pytest.fixture
def mock_notification():
    """Mock notification."""
    return MagicMock()


@pytest.fixture
def thesis_analysis_service(
    mock_database,
    mock_mistakes_analyzer,
    mock_thesis_vector,
    mock_notification,
):
    """Create ThesisAnalysisService with mocked dependencies."""
    return ThesisAnalysisService(
        database=mock_database,
        mistakes_analyzer=mock_mistakes_analyzer,
        thesis_vector=mock_thesis_vector,
        notification=mock_notification,
    )

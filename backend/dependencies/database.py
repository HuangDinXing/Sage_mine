from collections.abc import AsyncGenerator

from dependency_injector.wiring import Provide, inject
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer


@inject
async def get_db_session_dependency(
    database=Depends(Provide[ApplicationContainer.database]),
) -> AsyncGenerator[AsyncSession]:
    """
    FastAPI dependency to provide database session with proper DI.

    Automatically injects database instance from container
    and provides a properly configured database session.

    Args:
        database: Database instance injected from container

    Yields:
        AsyncSession: Database session with automatic cleanup
    """
    async with database.get_session() as session:
        yield session

from collections.abc import AsyncGenerator
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.containers import ApplicationContainer
from db.database import Database


@inject
async def get_db_session_dependency(
    database: Annotated[Database, Depends(Provide[ApplicationContainer.database])],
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


DbSession = Annotated[AsyncSession, Depends(get_db_session_dependency)]

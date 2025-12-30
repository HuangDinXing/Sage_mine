from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from dependencies.database import get_db_session_dependency
from models.db import User
from services.auth_service import AuthService

# HTTP Bearer token scheme
security = HTTPBearer()


@inject
async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    auth_service: Annotated[AuthService, Depends(Provide[ApplicationContainer.auth_service])],
) -> User:
    """獲取當前登入用戶的依賴注入函數"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return await auth_service.get_current_user(credentials.credentials, db)


# 類型別名,方便在路由中使用
CurrentUser = Annotated[User, Depends(get_current_user)]

from typing import Annotated, Any

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from dependencies.auth import CurrentUser
from dependencies.database import get_db_session_dependency
from models import (
    PasswordReset,
    PasswordResetConfirm,
    Token,
    TokenRefresh,
    UserCreateRequest,
    UserLogin,
    UserResponse,
)
from models.base import APIResponse
from services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register/",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
)
@inject
async def register(
    user_create: UserCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    auth_service: Annotated[AuthService, Depends(Provide[ApplicationContainer.auth_service])],
) -> APIResponse[UserResponse]:
    """註冊新用戶"""
    user = await auth_service.register_user(user_create, session)
    return APIResponse.success(message="用戶註冊成功", data=user)


@router.post("/login/", response_model=APIResponse[Token])
@inject
async def login(
    user_login: UserLogin,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    auth_service: Annotated[AuthService, Depends(Provide[ApplicationContainer.auth_service])],
) -> APIResponse[Token]:
    """用戶登入"""
    result = await auth_service.login_user(user_login, session)
    token_data = Token(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        user=result["user"],
    )
    return APIResponse.success(message="登入成功", data=token_data)


@router.post("/refresh/", response_model=APIResponse[dict[str, Any]])
@inject
async def refresh_token(
    token_refresh: TokenRefresh,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    auth_service: Annotated[AuthService, Depends(Provide[ApplicationContainer.auth_service])],
) -> APIResponse[dict[str, Any]]:
    """刷新 access token"""
    result = await auth_service.refresh_access_token(
        token_refresh.refresh_token, session,
    )
    return APIResponse.success(message="Token 刷新成功", data=result)


@router.get("/me/", response_model=APIResponse[UserResponse])
async def get_current_user_info(current_user: CurrentUser) -> APIResponse[UserResponse]:
    """獲取當前用戶信息"""
    user_data = UserResponse.model_validate(current_user)
    return APIResponse.success(message="獲取用戶信息成功", data=user_data)


@router.post("/password-reset/", response_model=APIResponse[dict[str, Any]])
@inject
async def request_password_reset(
    password_reset: PasswordReset,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    auth_service: Annotated[AuthService, Depends(Provide[ApplicationContainer.auth_service])],
) -> APIResponse[dict[str, Any]]:
    """請求密碼重置"""
    result = await auth_service.reset_password_request(password_reset.email, session)
    return APIResponse.success(message="密碼重置請求已處理", data=result)


@router.post("/password-reset/confirm/", response_model=APIResponse[dict[str, Any]])
@inject
async def confirm_password_reset(
    reset_data: PasswordResetConfirm,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    auth_service: Annotated[AuthService, Depends(Provide[ApplicationContainer.auth_service])],
) -> APIResponse[dict[str, Any]]:
    """確認密碼重置"""
    result = await auth_service.reset_password_confirm(
        reset_data.token,
        reset_data.new_password,
        session,
    )
    return APIResponse.success(message="密碼重置成功", data=result)

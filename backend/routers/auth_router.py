from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from db_config import get_db_session
from dependencies.auth import CurrentUser
from models.base import (
    PasswordReset,
    PasswordResetConfirm,
    Token,
    TokenRefresh,
    UserCreate,
    UserLogin,
    UserResponse,
)
from services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])

auth_service = AuthService()


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register(
    user_create: UserCreate, db: Annotated[AsyncSession, Depends(get_db_session)]
):
    """註冊新用戶"""
    return await auth_service.register_user(user_create, db)


@router.post("/login", response_model=Token)
async def login(
    user_login: UserLogin, db: Annotated[AsyncSession, Depends(get_db_session)]
):
    """用戶登入"""
    result = await auth_service.login_user(user_login, db)
    return {
        "access_token": result["access_token"],
        "refresh_token": result["refresh_token"],
        "token_type": result["token_type"],
    }


@router.post("/refresh", response_model=dict)
async def refresh_token(
    token_refresh: TokenRefresh, db: Annotated[AsyncSession, Depends(get_db_session)]
):
    """刷新 access token"""
    return await auth_service.refresh_access_token(token_refresh.refresh_token, db)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: CurrentUser):
    """獲取當前用戶信息"""
    return UserResponse.model_validate(current_user)


@router.post("/password-reset")
async def request_password_reset(
    password_reset: PasswordReset, db: Annotated[AsyncSession, Depends(get_db_session)]
):
    """請求密碼重置"""
    return await auth_service.reset_password_request(password_reset.email, db)


@router.post("/password-reset/confirm")
async def confirm_password_reset(
    reset_data: PasswordResetConfirm,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    """確認密碼重置"""
    return await auth_service.reset_password_confirm(
        reset_data.token, reset_data.new_password, db
    )

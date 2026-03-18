from dependency_injector.wiring import inject
from fastapi import APIRouter, Request, status

from dependencies.auth import AuthServiceDepend, CurrentUser
from dependencies.database import DbSession
from middleware.rate_limit import limiter
from models import (
    PasswordReset,
    PasswordResetConfirm,
    PasswordResetConfirmResponse,
    PasswordResetRequestResponse,
    Token,
    TokenRefresh,
    TokenRefreshResponse,
    UserCreateRequest,
    UserLogin,
    UserResponse,
)
from models.base import APIResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register/",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
@inject
async def register(
    request: Request,  # noqa: ARG001
    user_create: UserCreateRequest,
    session: DbSession,
    auth_service: AuthServiceDepend,
) -> APIResponse[UserResponse]:
    user = await auth_service.register(user_create, session)

    return APIResponse.success(message="User registered successfully", data=user)


@router.post("/login/", response_model=APIResponse[Token])
@limiter.limit("10/minute")
@inject
async def login(
    request: Request,  # noqa: ARG001
    user_login: UserLogin,
    session: DbSession,
    auth_service: AuthServiceDepend,
) -> APIResponse[Token]:
    token = await auth_service.login(user_login, session)

    return APIResponse.success(message="Login successful", data=token)


@router.post("/refresh/", response_model=APIResponse[TokenRefreshResponse])
@limiter.limit("30/minute")
@inject
async def refresh_token(
    request: Request,  # noqa: ARG001
    token_refresh: TokenRefresh,
    session: DbSession,
    auth_service: AuthServiceDepend,
) -> APIResponse[TokenRefreshResponse]:
    result = await auth_service.refresh_access_token(
        token_refresh.refresh_token,
        session,
    )

    return APIResponse.success(message="Token refreshed successfully", data=result)


@router.get("/me/", response_model=APIResponse[UserResponse])
async def get_current_user_info(current_user: CurrentUser) -> APIResponse[UserResponse]:
    user_data = UserResponse.model_validate(current_user)

    return APIResponse.success(
        message="User info retrieved successfully",
        data=user_data,
    )


@router.post(
    "/password-reset/",
    response_model=APIResponse[PasswordResetRequestResponse],
)
@limiter.limit("5/hour")
@inject
async def request_password_reset(
    request: Request,  # noqa: ARG001
    password_reset: PasswordReset,
    session: DbSession,
    auth_service: AuthServiceDepend,
) -> APIResponse[PasswordResetRequestResponse]:
    result = await auth_service.reset_password_request(password_reset.email, session)

    return APIResponse.success(message="Password reset request processed", data=result)


@router.post(
    "/password-reset/confirm/",
    response_model=APIResponse[PasswordResetConfirmResponse],
)
@limiter.limit("5/hour")
@inject
async def confirm_password_reset(
    request: Request,  # noqa: ARG001
    reset_data: PasswordResetConfirm,
    session: DbSession,
    auth_service: AuthServiceDepend,
) -> APIResponse[PasswordResetConfirmResponse]:
    result = await auth_service.reset_password_confirm(
        reset_data.token,
        reset_data.new_password,
        session,
    )

    return APIResponse.success(message="Password reset successful", data=result)

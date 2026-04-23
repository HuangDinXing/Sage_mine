from fastapi import APIRouter, Request, status

from dependencies.auth import CurrentUser
from dependencies.services import AuthServiceDep
from middleware.rate_limit import limiter
from schemas import (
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
from schemas.base import APIResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register/",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
async def register(
    request: Request,  # noqa: ARG001
    user_create: UserCreateRequest,
    auth_service: AuthServiceDep,
) -> APIResponse[UserResponse]:
    user = await auth_service.register(user_create)

    return APIResponse.success(message="User registered successfully", data=user)


@router.post("/login/", response_model=APIResponse[Token])
@limiter.limit("10/minute")
async def login(
    request: Request,  # noqa: ARG001
    user_login: UserLogin,
    auth_service: AuthServiceDep,
) -> APIResponse[Token]:
    token = await auth_service.login(user_login)

    return APIResponse.success(message="Login successful", data=token)


@router.post("/refresh/", response_model=APIResponse[TokenRefreshResponse])
@limiter.limit("30/minute")
async def refresh_token(
    request: Request,  # noqa: ARG001
    token_refresh: TokenRefresh,
    auth_service: AuthServiceDep,
) -> APIResponse[TokenRefreshResponse]:
    result = await auth_service.refresh_access_token(
        token_refresh.refresh_token,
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
async def request_password_reset(
    request: Request,  # noqa: ARG001
    password_reset: PasswordReset,
    auth_service: AuthServiceDep,
) -> APIResponse[PasswordResetRequestResponse]:
    result = await auth_service.reset_password_request(password_reset.email)

    return APIResponse.success(message="Password reset request processed", data=result)


@router.post(
    "/password-reset/confirm/",
    response_model=APIResponse[PasswordResetConfirmResponse],
)
@limiter.limit("5/hour")
async def confirm_password_reset(
    request: Request,  # noqa: ARG001
    reset_data: PasswordResetConfirm,
    auth_service: AuthServiceDep,
) -> APIResponse[PasswordResetConfirmResponse]:
    result = await auth_service.reset_password_confirm(
        reset_data.token,
        reset_data.new_password,
    )

    return APIResponse.success(message="Password reset successful", data=result)

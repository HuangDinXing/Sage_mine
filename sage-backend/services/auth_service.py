import asyncio
from uuid import UUID

import bcrypt

from core.uow import UnitOfWork
from exceptions.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
)
from models import User
from schemas.auth import (
    PasswordResetConfirmResponse,
    PasswordResetRequestResponse,
    Token,
    TokenRefreshResponse,
)
from schemas.user import UserCreateData, UserCreateRequest, UserLogin, UserResponse
from utils.jwt_util import JWTUtil


class AuthService:
    def __init__(self, uow: UnitOfWork, jwt_util: JWTUtil):
        self._uow = uow
        self._jwt_util = jwt_util

    async def register(
        self,
        user_create: UserCreateRequest,
    ) -> UserResponse:
        existing_user = await self._uow.users.get_by_email(
            user_create.email,
        )
        if existing_user:
            raise ConflictError(message="Email already registered")

        existing_username = await self._uow.users.get_by_username(
            user_create.username,
        )
        if existing_username:
            raise ConflictError(message="Username already taken")

        hashed = await self._hash_password(user_create.password)
        repo_data = UserCreateData(
            username=user_create.username,
            email=user_create.email,
            hashed_password=hashed,
        )

        user = await self._uow.users.create(repo_data)

        return UserResponse.model_validate(user)

    async def login(
        self,
        user_login: UserLogin,
    ) -> Token:
        user = await self._authenticate_user(user_login)

        token_data = {"sub": str(user.id), "email": user.email}
        access_token = self._jwt_util.create_access_token(token_data)
        refresh_token = self._jwt_util.create_refresh_token(token_data)

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.model_validate(user),
        )

    async def refresh_access_token(
        self,
        refresh_token: str,
    ) -> TokenRefreshResponse:
        payload = self._jwt_util.verify_token(refresh_token, "refresh")
        user_id = payload.get("sub")

        if user_id is None:
            raise AuthenticationError(message="Invalid refresh token")

        user = await self._uow.users.get_by_id(UUID(user_id))
        if not user:
            raise NotFoundError(resource="User")

        token_data = {"sub": str(user.id), "email": user.email}
        access_token = self._jwt_util.create_access_token(token_data)

        return TokenRefreshResponse(access_token=access_token)

    async def get_current_user(self, token: str) -> User:
        payload = self._jwt_util.verify_token(token, "access")
        user_id = payload.get("sub")

        if user_id is None:
            raise AuthenticationError(message="Could not validate credentials")

        user = await self._uow.users.get_by_id(UUID(user_id))
        if user is None:
            raise NotFoundError(resource="User")

        return user

    async def reset_password_request(
        self,
        email: str,
    ) -> PasswordResetRequestResponse:
        user = await self._uow.users.get_by_email(email)
        if not user:
            return PasswordResetRequestResponse(
                message="If the email exists, a password reset link has been sent",
            )

        reset_data = {"sub": str(user.id)}
        reset_token = self._jwt_util.create_reset_token(reset_data)

        return PasswordResetRequestResponse(
            message="Password reset token generated",
            reset_token=reset_token,
        )

    async def reset_password_confirm(
        self,
        token: str,
        new_password: str,
    ) -> PasswordResetConfirmResponse:
        payload = self._jwt_util.verify_token(token, "password_reset")

        user_id = payload.get("sub")
        if user_id is None:
            raise AuthenticationError(message="Invalid reset token")

        user = await self._uow.users.get_by_id(UUID(user_id))
        if not user:
            raise NotFoundError(resource="User")

        hashed = await self._hash_password(new_password)
        await self._uow.users.update_password(user.id, hashed)

        return PasswordResetConfirmResponse(
            message="Password has been reset successfully",
        )

    async def _authenticate_user(
        self,
        user_login: UserLogin,
    ) -> User:
        user = await self._uow.users.get_by_email(user_login.email)

        if not user:
            raise AuthenticationError(message="Incorrect email or password")

        if not await self._verify_password(user_login.password, user.hashed_password):
            raise AuthenticationError(message="Incorrect email or password")

        return user

    async def _hash_password(self, password: str) -> str:
        return await asyncio.to_thread(
            lambda: bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode(
                "utf-8",
            ),
        )

    async def _verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return await asyncio.to_thread(
            bcrypt.checkpw,
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )

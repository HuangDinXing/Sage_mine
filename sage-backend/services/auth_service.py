import asyncio
from uuid import UUID

import bcrypt
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exceptions import ConflictError, NotFoundError, ValidationError
from models.auth import (
    PasswordResetConfirmResponse,
    PasswordResetRequestResponse,
    Token,
    TokenRefreshResponse,
)
from models.db import User
from models.user import UserCreateData, UserCreateRequest, UserLogin, UserResponse
from repositories.user_repository import UserRepository
from utils.jwt_util import JWTUtil


class AuthService:
    def __init__(self, jwt_util: JWTUtil):
        self.jwt_util = jwt_util

    async def register(
        self,
        user_create: UserCreateRequest,
        session: AsyncSession,
    ) -> UserResponse:
        user_repository = UserRepository(session=session)

        existing_user = await user_repository.get_user_by_email(
            user_create.email,
        )
        if existing_user:
            raise ConflictError(message="Email already registered")

        existing_username = await user_repository.get_user_by_username(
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

        user = await user_repository.create_user(repo_data)

        return UserResponse.model_validate(user)

    async def login(
        self,
        user_login: UserLogin,
        session: AsyncSession,
    ) -> Token:
        user = await self._authenticate_user(user_login, session)

        token_data = {"sub": str(user.id), "email": user.email}
        access_token = self.jwt_util.create_access_token(token_data)
        refresh_token = self.jwt_util.create_refresh_token(token_data)

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.model_validate(user),
        )

    async def refresh_access_token(
        self,
        refresh_token: str,
        session: AsyncSession,
    ) -> TokenRefreshResponse:
        payload = self.jwt_util.verify_token(refresh_token, "refresh")
        user_id = payload.get("sub")

        if user_id is None:
            raise ValidationError(message="Invalid refresh token")

        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_id(UUID(user_id))
        if not user:
            raise NotFoundError(resource="User")

        token_data = {"sub": str(user.id), "email": user.email}
        access_token = self.jwt_util.create_access_token(token_data)

        return TokenRefreshResponse(access_token=access_token)

    async def get_current_user(self, token: str, session: AsyncSession) -> User:
        payload = self.jwt_util.verify_token(token, "access")
        user_id = payload.get("sub")

        if user_id is None:
            raise ValidationError(message="Could not validate credentials")

        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_id(UUID(user_id))
        if user is None:
            raise NotFoundError(resource="User")

        return user

    async def reset_password_request(
        self,
        email: str,
        session: AsyncSession,
    ) -> PasswordResetRequestResponse:
        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_email(email)
        if not user:
            return PasswordResetRequestResponse(
                message="If the email exists, a password reset link has been sent",
            )

        reset_data = {"sub": str(user.id)}
        reset_token = self.jwt_util.create_reset_token(reset_data)

        return PasswordResetRequestResponse(
            message="Password reset token generated",
            reset_token=reset_token,
        )

    async def reset_password_confirm(
        self,
        token: str,
        new_password: str,
        session: AsyncSession,
    ) -> PasswordResetConfirmResponse:
        payload = self.jwt_util.verify_token(token, "password_reset")

        user_id = payload.get("sub")
        if user_id is None:
            raise ValidationError(message="Invalid reset token")

        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_id(UUID(user_id))
        if not user:
            raise NotFoundError(resource="User")

        hashed = await self._hash_password(new_password)
        await user_repository.update_user_password(user.id, hashed)

        return PasswordResetConfirmResponse(
            message="Password has been reset successfully",
        )

    async def _authenticate_user(
        self,
        user_login: UserLogin,
        session: AsyncSession,
    ) -> User:
        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_email(user_login.email)

        if not user:
            raise ValidationError(message="Incorrect email or password")

        if not await self._verify_password(user_login.password, user.hashed_password):
            raise ValidationError(message="Incorrect email or password")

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

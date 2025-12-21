import datetime
from uuid import UUID

import bcrypt
from fastapi import HTTPException, status
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from models.base import UserCreate, UserLogin, UserResponse
from models.db import User
from repositories.user_repository import UserRepository
from utils.config import Config


# Direct bcrypt usage instead of passlib
def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


class AuthService:
    """用戶認證和管理服務"""

    def __init__(self, config: Config):
        self.config = config

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """驗證密碼"""
        return verify_password(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        """加密密碼"""
        return hash_password(password)

    def create_access_token(self, data: dict) -> str:
        """創建 access token"""
        to_encode = data.copy()
        expire = datetime.datetime.utcnow() + datetime.timedelta(
            minutes=self.config.access_token_expire_minutes,
        )
        to_encode.update({"exp": expire, "type": "access"})
        return jwt.encode(
            to_encode,
            self.config.jwt_secret_key,
            algorithm=self.config.jwt_algorithm,
        )

    def create_refresh_token(self, data: dict) -> str:
        """創建 refresh token"""
        to_encode = data.copy()
        expire = datetime.datetime.utcnow() + datetime.timedelta(
            days=self.config.refresh_token_expire_days,
        )
        to_encode.update({"exp": expire, "type": "refresh"})
        return jwt.encode(
            to_encode,
            self.config.jwt_secret_key,
            algorithm=self.config.jwt_algorithm,
        )

    def verify_token(self, token: str, token_type: str = "access") -> dict:
        """驗證 token"""
        try:
            payload = jwt.decode(
                token,
                self.config.jwt_secret_key,
                algorithms=[self.config.jwt_algorithm],
            )

            # 檢查 token 類型
            if payload.get("type") != token_type:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token type",
                )

            return payload
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
            )

    async def register_user(
        self,
        user_create: UserCreate,
        session: AsyncSession,
    ) -> UserResponse:
        """註冊新用戶"""
        from models.db import UserConfig

        user_repository = UserRepository(session=session)

        # 檢查 email 是否已存在
        existing_user = await user_repository.get_user_by_email(
            user_create.email,
        )
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        existing_username = await user_repository.get_user_by_username(
            user_create.username,
        )
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken",
            )

        # 創建新用戶
        hashed_password = self.get_password_hash(user_create.password)
        user_data = {
            "username": user_create.username,
            "email": user_create.email,
            "hashed_password": hashed_password,
        }

        user = await user_repository.create_user(user_data)

        # 自動創建空的 UserConfig
        user_config = UserConfig(user_id=user.id)
        session.add(user_config)

        return UserResponse.model_validate(user)

    async def authenticate_user(
        self,
        user_login: UserLogin,
        session: AsyncSession,
    ) -> User | None:
        """驗證用戶登入"""
        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_email(user_login.email)
        if not user:
            return None
        if not self.verify_password(user_login.password, user.hashed_password):
            return None
        return user

    async def login_user(self, user_login: UserLogin, session: AsyncSession) -> dict:
        """用戶登入"""
        user = await self.authenticate_user(user_login, session)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )

        # 創建 tokens
        token_data = {"sub": str(user.id), "email": user.email}
        access_token = self.create_access_token(token_data)
        refresh_token = self.create_refresh_token(token_data)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": UserResponse.model_validate(user),
        }

    async def refresh_access_token(
        self,
        refresh_token: str,
        session: AsyncSession,
    ) -> dict:
        """刷新 access token"""
        payload = self.verify_token(refresh_token, "refresh")
        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )

        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_id(UUID(user_id))
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        # 創建新的 access token
        token_data = {"sub": str(user.id), "email": user.email}
        access_token = self.create_access_token(token_data)

        return {"access_token": access_token, "token_type": "bearer"}

    async def get_current_user(self, token: str, session: AsyncSession) -> User:
        """根據 token 獲取當前用戶"""
        payload = self.verify_token(token, "access")
        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
            )

        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_id(UUID(user_id))
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        return user

    async def reset_password_request(self, email: str, session: AsyncSession) -> dict:
        """密碼重置請求（生成重置 token）"""
        user_repository = UserRepository(session=session)
        user = await user_repository.get_user_by_email(email)
        if not user:
            # 為了安全起見，即使用戶不存在也返回成功消息
            return {
                "message": "If the email exists, a password reset link has been sent",
            }

        # 創建密碼重置 token（較短的過期時間）
        reset_data = {"sub": str(user.id), "type": "password_reset"}
        reset_token = jwt.encode(
            {
                **reset_data,
                "exp": datetime.datetime.utcnow()
                + datetime.timedelta(hours=1),  # 1小時過期
            },
            self.config.jwt_secret_key,
            algorithm=self.config.jwt_algorithm,
        )

        # 在實際應用中，這裡應該發送郵件包含重置連結
        # 現在只是返回 token（僅用於開發/測試）
        return {
            "message": "Password reset token generated",
            "reset_token": reset_token,  # 生產環境中應該通過郵件發送
        }

    async def reset_password_confirm(
        self,
        token: str,
        new_password: str,
        session: AsyncSession,
    ) -> dict:
        """確認密碼重置"""
        try:
            payload = jwt.decode(
                token,
                self.config.jwt_secret_key,
                algorithms=[self.config.jwt_algorithm],
            )

            if payload.get("type") != "password_reset":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid reset token",
                )

            user_id = payload.get("sub")
            if user_id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid reset token",
                )

            user_repository = UserRepository(session=session)
            user = await user_repository.get_user_by_id(UUID(user_id))
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User not found",
                )

            # 更新密碼
            hashed_password = self.get_password_hash(new_password)
            await user_repository.update_user_password(
                user.id,
                hashed_password,
            )

            return {"message": "Password has been reset successfully"}

        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token",
            )

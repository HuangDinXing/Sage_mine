import datetime
from typing import Optional
from uuid import UUID

import bcrypt
from fastapi import HTTPException, status
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from config.config import get_config
from models.base import UserCreate, UserLogin, UserResponse
from models.db import User
from repositories.user_repository import UserRepository

config = get_config()


# Direct bcrypt usage instead of passlib
def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


class AuthService:
    def __init__(self):
        self.config = config
        self.user_repository = UserRepository()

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
            minutes=self.config.ACCESS_TOKEN_EXPIRE_MINUTES
        )
        to_encode.update({"exp": expire, "type": "access"})
        encoded_jwt = jwt.encode(
            to_encode, self.config.JWT_SECRET_KEY, algorithm=self.config.JWT_ALGORITHM
        )
        return encoded_jwt

    def create_refresh_token(self, data: dict) -> str:
        """創建 refresh token"""
        to_encode = data.copy()
        expire = datetime.datetime.utcnow() + datetime.timedelta(
            days=self.config.REFRESH_TOKEN_EXPIRE_DAYS
        )
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(
            to_encode, self.config.JWT_SECRET_KEY, algorithm=self.config.JWT_ALGORITHM
        )
        return encoded_jwt

    def verify_token(self, token: str, token_type: str = "access") -> dict:
        """驗證 token"""
        try:
            payload = jwt.decode(
                token,
                self.config.JWT_SECRET_KEY,
                algorithms=[self.config.JWT_ALGORITHM],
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
        self, user_create: UserCreate, db: AsyncSession
    ) -> UserResponse:
        """註冊新用戶"""
        # 檢查用戶是否已存在
        existing_user = await self.user_repository.get_user_by_email(
            user_create.email, db
        )
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        existing_username = await self.user_repository.get_user_by_username(
            user_create.username, db
        )
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken"
            )

        # 創建新用戶
        hashed_password = self.get_password_hash(user_create.password)
        user_data = {
            "username": user_create.username,
            "email": user_create.email,
            "hashed_password": hashed_password,
        }

        user = await self.user_repository.create_user(user_data, db)
        return UserResponse.model_validate(user)

    async def authenticate_user(
        self, user_login: UserLogin, db: AsyncSession
    ) -> Optional[User]:
        """驗證用戶登入"""
        user = await self.user_repository.get_user_by_email(user_login.email, db)
        if not user:
            return None
        if not self.verify_password(user_login.password, user.hashed_password):
            return None
        return user

    async def login_user(self, user_login: UserLogin, db: AsyncSession) -> dict:
        """用戶登入"""
        user = await self.authenticate_user(user_login, db)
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

    async def refresh_access_token(self, refresh_token: str, db: AsyncSession) -> dict:
        """刷新 access token"""
        payload = self.verify_token(refresh_token, "refresh")
        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )

        user = await self.user_repository.get_user_by_id(UUID(user_id), db)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        # 創建新的 access token
        token_data = {"sub": str(user.id), "email": user.email}
        access_token = self.create_access_token(token_data)

        return {"access_token": access_token, "token_type": "bearer"}

    async def get_current_user(self, token: str, db: AsyncSession) -> User:
        """根據 token 獲取當前用戶"""
        payload = self.verify_token(token, "access")
        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
            )

        user = await self.user_repository.get_user_by_id(UUID(user_id), db)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        return user

    async def reset_password_request(self, email: str, db: AsyncSession) -> dict:
        """密碼重置請求（生成重置 token）"""
        user = await self.user_repository.get_user_by_email(email, db)
        if not user:
            # 為了安全起見，即使用戶不存在也返回成功消息
            return {
                "message": "If the email exists, a password reset link has been sent"
            }

        # 創建密碼重置 token（較短的過期時間）
        reset_data = {"sub": str(user.id), "type": "password_reset"}
        reset_token = jwt.encode(
            {
                **reset_data,
                "exp": datetime.datetime.utcnow()
                + datetime.timedelta(hours=1),  # 1小時過期
            },
            self.config.JWT_SECRET_KEY,
            algorithm=self.config.JWT_ALGORITHM,
        )

        # 在實際應用中，這裡應該發送郵件包含重置連結
        # 現在只是返回 token（僅用於開發/測試）
        return {
            "message": "Password reset token generated",
            "reset_token": reset_token,  # 生產環境中應該通過郵件發送
        }

    async def reset_password_confirm(
        self, token: str, new_password: str, db: AsyncSession
    ) -> dict:
        """確認密碼重置"""
        try:
            payload = jwt.decode(
                token,
                self.config.JWT_SECRET_KEY,
                algorithms=[self.config.JWT_ALGORITHM],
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

            user = await self.user_repository.get_user_by_id(UUID(user_id), db)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail="User not found"
                )

            # 更新密碼
            hashed_password = self.get_password_hash(new_password)
            await self.user_repository.update_user_password(
                user.id, hashed_password, db
            )

            return {"message": "Password has been reset successfully"}

        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token",
            )

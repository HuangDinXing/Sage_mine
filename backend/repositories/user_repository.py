from typing import Optional
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import User


class UserRepository:
    async def get_user_by_id(self, user_id: UUID, db: AsyncSession) -> Optional[User]:
        """根據 ID 獲取用戶"""
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str, db: AsyncSession) -> Optional[User]:
        """根據 email 獲取用戶"""
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_user_by_username(
        self, username: str, db: AsyncSession
    ) -> Optional[User]:
        """根據 username 獲取用戶"""
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def create_user(self, user_data: dict, db: AsyncSession) -> User:
        """創建新用戶"""
        user = User(**user_data)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def update_user_password(
        self, user_id: UUID, hashed_password: str, db: AsyncSession
    ) -> None:
        """更新用戶密碼"""
        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(hashed_password=hashed_password)
        )
        await db.commit()

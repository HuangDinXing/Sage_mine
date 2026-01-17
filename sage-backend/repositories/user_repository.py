from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import User
from models.user import UserCreateData


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        """根據 ID 獲取用戶"""
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> User | None:
        """根據 email 獲取用戶"""
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> User | None:
        """根據 username 獲取用戶"""
        result = await self.session.execute(
            select(User).where(User.username == username),
        )
        return result.scalar_one_or_none()

    async def create_user(self, data: UserCreateData) -> User:
        """創建新用戶"""
        user = User(
            username=data.username,
            email=data.email,
            hashed_password=data.hashed_password,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update_user_password(
        self,
        user_id: UUID,
        hashed_password: str,
    ) -> None:
        """更新用戶密碼"""
        await self.session.execute(
            update(User)
            .where(User.id == user_id)
            .values(hashed_password=hashed_password),
        )

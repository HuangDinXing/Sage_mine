from uuid import UUID

from sqlalchemy import select
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import User
from models.user import UserCreateData


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))

        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.username == username),
        )

        return result.scalar_one_or_none()

    async def create(self, data: UserCreateData) -> User:
        user = User(**data.model_dump())

        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def update_password(
        self,
        user_id: UUID,
        hashed_password: str,
    ) -> None:
        await self.session.execute(
            sqlalchemy_update(User)
            .where(User.id == user_id)
            .values(hashed_password=hashed_password),
        )

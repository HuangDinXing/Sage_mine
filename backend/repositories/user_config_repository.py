"""Repository for UserConfig model."""

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import UserConfig


class UserConfigRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> UserConfig | None:
        result = await self.session.execute(
            select(UserConfig).where(UserConfig.user_id == user_id),
        )
        return result.scalar_one_or_none()

    async def create(self, config_data: dict) -> UserConfig:
        config = UserConfig(**config_data)
        self.session.add(config)
        await self.session.flush()
        await self.session.refresh(config)
        return config

    async def update(self, config_id: UUID, update_data: dict) -> UserConfig:
        await self.session.execute(
            update(UserConfig).where(UserConfig.id == config_id).values(**update_data),
        )
        await self.session.flush()

        result = await self.session.execute(
            select(UserConfig).where(UserConfig.id == config_id),
        )
        return result.scalar_one()

    async def delete(self, config_id: UUID) -> None:
        result = await self.session.execute(
            select(UserConfig).where(UserConfig.id == config_id),
        )
        config = result.scalar_one_or_none()
        if config:
            await self.session.delete(config)
            await self.session.flush()

    async def create_or_update(
        self,
        user_id: UUID,
        api_key: str,
    ) -> UserConfig:
        existing_config = await self.get_by_user_id(user_id)

        if existing_config:
            return await self.update(
                existing_config.id,
                {"api_key": api_key},
            )

        return await self.create(
            {
                "user_id": user_id,
                "api_key": api_key,
            },
        )

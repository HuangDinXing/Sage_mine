#!/usr/bin/env python3

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.base import Language
from models.db import UserConfig


class UserConfigRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> UserConfig | None:
        result = await self.session.execute(
            select(UserConfig).where(UserConfig.user_id == user_id),
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        user_id: UUID,
        language: Language,
    ) -> UserConfig:
        config = UserConfig(
            user_id=user_id,
            language=language.value,
            api_key=None,
            custom_rules=None,
        )
        self.session.add(config)
        await self.session.flush()
        await self.session.refresh(config)
        return config

    async def update(
        self,
        config_id: UUID,
        language: Language,
        custom_rules: str | None = None,
    ) -> UserConfig:
        await self.session.execute(
            update(UserConfig)
            .where(UserConfig.id == config_id)
            .values(
                language=language.value,
                custom_rules=custom_rules,
            ),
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

    async def upsert_api_key(self, user_id: UUID, api_key: str | None) -> UserConfig:
        existing_config = await self.get_by_user_id(user_id)

        if existing_config:
            await self.session.execute(
                update(UserConfig)
                .where(UserConfig.id == existing_config.id)
                .values(api_key=api_key),
            )
            await self.session.flush()

            result = await self.session.execute(
                select(UserConfig).where(UserConfig.id == existing_config.id),
            )
            return result.scalar_one()

        return await self.create(
            user_id=user_id,
            language=Language.ZH_TW,
            api_key=api_key,
        )

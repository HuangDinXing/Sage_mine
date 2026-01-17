from uuid import UUID

from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models import Language
from models.db import UserConfig
from models.user import UserConfigCreateData, UserConfigUpdateData


class UserConfigRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> UserConfig | None:
        result = await self.session.execute(
            select(UserConfig).where(UserConfig.user_id == user_id),
        )
        return result.scalar_one_or_none()

    async def create(self, data: UserConfigCreateData) -> UserConfig:
        config = UserConfig(
            user_id=data.user_id,
            language=data.language.value,
            api_key=None,
            custom_rules=None,
        )
        self.session.add(config)
        await self.session.flush()
        await self.session.refresh(config)
        return config

    async def update(self, data: UserConfigUpdateData) -> UserConfig:
        await self.session.execute(
            update(UserConfig)
            .where(UserConfig.id == data.config_id)
            .values(
                language=data.language.value,
                custom_rules=data.custom_rules,
            ),
        )
        await self.session.flush()

        result = await self.session.execute(
            select(UserConfig).where(UserConfig.id == data.config_id),
        )
        return result.scalar_one()

    async def delete(self, config_id: UUID) -> None:
        await self.session.execute(
            sqlalchemy_delete(UserConfig).where(UserConfig.id == config_id),
        )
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

        config = UserConfig(
            user_id=user_id,
            language=Language.ZH_TW,
            api_key=api_key,
            custom_rules=None,
        )
        self.session.add(config)
        await self.session.flush()
        await self.session.refresh(config)

        return config

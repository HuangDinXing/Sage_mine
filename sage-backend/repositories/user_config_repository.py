from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import select
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import UserConfig
from models.user import UserConfigCreateData, UserConfigUpdateData

if TYPE_CHECKING:
    from sqlalchemy.engine import CursorResult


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
            custom_rules=None,
        )

        self.session.add(config)
        await self.session.flush()
        await self.session.refresh(config)

        return config

    async def update(self, data: UserConfigUpdateData) -> UserConfig | None:
        stmt = (
            sqlalchemy_update(UserConfig)
            .where(UserConfig.id == data.config_id)
            .values(**data.model_dump(exclude={"config_id"}))
            .returning(UserConfig)
        )

        result = await self.session.execute(stmt)

        await self.session.flush()

        return result.scalar_one_or_none()

    async def delete(self, config_id: UUID) -> bool:
        result: CursorResult[tuple[()]] = await self.session.execute(  # type: ignore[assignment]
            sqlalchemy_delete(UserConfig).where(UserConfig.id == config_id),
        )

        await self.session.flush()

        return (result.rowcount or 0) > 0

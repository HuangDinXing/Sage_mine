"""User configuration service."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import UserConfig
from services.api_key_validator import APIKeyValidator


class UserConfigService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.api_key_validator = APIKeyValidator()

    async def get_or_create_config(self, user_id: UUID) -> UserConfig:
        result = await self.session.execute(
            select(UserConfig).where(UserConfig.user_id == user_id),
        )
        config = result.scalar_one_or_none()

        if config is None:
            config = UserConfig(user_id=user_id)
            self.session.add(config)
            await self.session.commit()
            await self.session.refresh(config)

        return config

    async def update_api_key(self, user_id: UUID, api_key: str) -> UserConfig:
        is_valid = await self.api_key_validator.validate_api_key(api_key)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid API key or API key does not have required permissions",
            )

        config = await self.get_or_create_config(user_id)
        config.api_key = api_key
        await self.session.commit()
        await self.session.refresh(config)

        return config

    async def delete_api_key(self, user_id: UUID) -> None:
        result = await self.session.execute(
            select(UserConfig).where(UserConfig.user_id == user_id),
        )
        config = result.scalar_one_or_none()

        if config is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User configuration not found",
            )

        await self.session.delete(config)
        await self.session.commit()

    async def has_api_key(self, user_id: UUID) -> bool:
        result = await self.session.execute(
            select(UserConfig).where(UserConfig.user_id == user_id),
        )
        config = result.scalar_one_or_none()

        return config is not None and config.api_key is not None

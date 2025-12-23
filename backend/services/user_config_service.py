"""User configuration service."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.base import Language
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
            config = UserConfig(user_id=user_id, language=Language.ZH_TW.value)
            self.session.add(config)
            await self.session.commit()
            await self.session.refresh(config)

        return config

    async def update_config(
        self,
        user_id: UUID,
        language: str,
    ) -> UserConfig:
        if language is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No update fields provided",
            )

        allowed = {l.value for l in Language}
        if language not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid language. Allowed values: {', '.join(sorted(allowed))}",
            )

        config = await self.get_or_create_config(user_id)

        config.language = language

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

        config.api_key = None
        await self.session.commit()
        await self.session.refresh(config)

    async def set_api_key(self, user_id: UUID, api_key: str) -> UserConfig:
        """Validate and set API key for the given user."""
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

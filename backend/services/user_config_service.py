"""User configuration service."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.base import Language
from models.db import UserConfig
from repositories.user_config_repository import UserConfigRepository
from services.api_key_validator import APIKeyValidator


class UserConfigService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.api_key_validator = APIKeyValidator()
        self.repo = UserConfigRepository(session)

    async def get_or_create_config(self, user_id: UUID) -> UserConfig:
        config = await self.repo.get_by_user_id(user_id)

        if config is None:
            config = await self.repo.create(
                user_id=user_id,
                language=Language.ZH_TW,
            )
            await self.session.commit()
            await self.session.refresh(config)

        return config

    async def update_config(
        self,
        user_id: UUID,
        language: Language,
    ) -> UserConfig:
        config = await self.get_or_create_config(user_id)

        updated = await self.repo.update(config.id, language=language)
        await self.session.commit()
        await self.session.refresh(updated)

        return updated

    async def delete_api_key(self, user_id: UUID) -> None:
        config = await self.repo.get_by_user_id(user_id)

        if config is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User configuration not found",
            )

        await self.repo.upsert_api_key(user_id, None)
        await self.session.commit()

    async def set_api_key(self, user_id: UUID, api_key: str) -> UserConfig:
        is_valid = await self.api_key_validator.validate_api_key(api_key)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid API key or API key does not have required permissions",
            )

        config = await self.repo.upsert_api_key(user_id, api_key)
        await self.session.commit()
        await self.session.refresh(config)

        return config

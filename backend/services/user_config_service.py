#!/usr/bin/env python3

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from agents.mistakes_analysis.rule_parser import (
    parse_rules_from_string,
)
from models.base import Language
from models.db import UserConfig
from repositories.user_config_repository import UserConfigRepository
from services.api_key_validator import APIKeyValidator


class UserConfigService:
    def __init__(self, api_key_validator: APIKeyValidator) -> None:
        self.__api_key_validator = api_key_validator

    async def get_or_create_config(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> UserConfig:
        repo = UserConfigRepository(session)
        config = await repo.get_by_user_id(user_id)

        if config is None:
            config = await repo.create(
                user_id=user_id,
                language=Language.ZH_TW,
            )

        return config

    async def update_config(
        self,
        session: AsyncSession,
        user_id: UUID,
        language: Language,
        custom_rules: str | None = None,
    ) -> UserConfig:
        config = await self.get_or_create_config(session, user_id)

        repo = UserConfigRepository(session)

        if custom_rules is not None:
            if custom_rules.strip() == "":
                # Accept empty string as clearing the custom_rules
                pass
            else:
                try:
                    # Will raise ValueError on invalid format
                    parse_rules_from_string(custom_rules)
                except ValueError as e:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid custom rules: {e}",
                    ) from e

        return await repo.update(
            config.id, language=language, custom_rules=custom_rules
        )

    async def delete_api_key(self, session: AsyncSession, user_id: UUID) -> None:
        repo = UserConfigRepository(session)
        config = await repo.get_by_user_id(user_id)

        if config is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User configuration not found",
            )

        await repo.upsert_api_key(user_id, None)

    async def set_api_key(
        self,
        session: AsyncSession,
        user_id: UUID,
        api_key: str,
    ) -> UserConfig:
        is_valid = await self.__api_key_validator.validate_api_key(api_key)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid API key or API key does not have required permissions",
            )

        repo = UserConfigRepository(session)

        return await repo.upsert_api_key(user_id, api_key)

#!/usr/bin/env python3

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.base import Language
from models.db import UserConfig
from models.rules import Rule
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
        custom_rules: list[Rule] | None = None,
    ) -> UserConfig:
        config = await self.get_or_create_config(session, user_id)

        repo = UserConfigRepository(session)

        custom_rules_str: str | None = None

        if custom_rules:
            from agents.mistakes_analysis.rule_parser import (
                rules_to_string,
            )

            custom_rules_str = rules_to_string(custom_rules)

        return await repo.update(
            config.id,
            language=language,
            custom_rules=custom_rules_str,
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

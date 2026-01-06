from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from agents.mistakes_analysis.rule_parser import rules_to_string
from models import Language
from models.user import (
    ApiKeyUpdateRequest,
    UserConfigCreateData,
    UserConfigResponse,
    UserConfigUpdateData,
    UserConfigUpdateRequest,
)
from repositories.user_config_repository import UserConfigRepository
from services.api_key_validator import APIKeyValidator


class UserConfigService:
    def __init__(self, api_key_validator: APIKeyValidator) -> None:
        self.__api_key_validator = api_key_validator

    async def get_or_create_config(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> UserConfigResponse:
        repo = UserConfigRepository(session)
        config = await repo.get_by_user_id(user_id)

        if config is None:
            repo_data = UserConfigCreateData(
                user_id=user_id,
                language=Language.ZH_TW,
            )
            config = await repo.create(repo_data)

        return UserConfigResponse.model_validate(config)

    async def update_config(
        self,
        session: AsyncSession,
        user_id: UUID,
        request: UserConfigUpdateRequest,
    ) -> UserConfigResponse:
        repo = UserConfigRepository(session)
        existing_config = await repo.get_by_user_id(user_id)

        if existing_config is None:
            # Create new config if not exists
            create_data = UserConfigCreateData(
                user_id=user_id,
                language=request.language,
            )
            existing_config = await repo.create(create_data)
        else:
            # Update existing config
            custom_rules_str: str | None = None

            if request.custom_rules:
                custom_rules_str = rules_to_string(request.custom_rules)

            repo_data = UserConfigUpdateData(
                config_id=existing_config.id,
                language=request.language,
                custom_rules=custom_rules_str,
            )

            existing_config = await repo.update(repo_data)

        return UserConfigResponse.model_validate(existing_config)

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
        request: ApiKeyUpdateRequest,
    ) -> UserConfigResponse:
        is_valid = await self.__api_key_validator.validate_api_key(request.api_key)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid API key or API key does not have required permissions",
            )

        repo = UserConfigRepository(session)
        config = await repo.upsert_api_key(user_id, request.api_key)

        return UserConfigResponse.model_validate(config)

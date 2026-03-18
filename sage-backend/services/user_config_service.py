from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from agents.review.rule_parser import rules_to_string
from models import Language
from models.provider import MASKED_CREDENTIAL
from models.user import (
    UserConfigCreateData,
    UserConfigResponse,
    UserConfigUpdateData,
    UserConfigUpdateRequest,
)
from repositories.user_config_repository import UserConfigRepository


class UserConfigService:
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

    async def upsert_config(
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

            if request.custom_rules is not None:
                custom_rules_str = rules_to_string(request.custom_rules)

            provider_data = request.provider_config.model_dump()

            # If api_key is masked (empty), preserve the existing value from DB
            if (
                "api_key" in provider_data
                and provider_data["api_key"] == MASKED_CREDENTIAL
                and existing_config.provider_config
            ):
                provider_data["api_key"] = existing_config.provider_config.get(
                    "api_key",
                    "",
                )

            repo_data = UserConfigUpdateData(
                config_id=existing_config.id,
                language=request.language,
                custom_rules=custom_rules_str,
                provider_config=provider_data,
                conversion_mode=request.conversion_mode,
            )

            existing_config = await repo.update(repo_data)

        return UserConfigResponse.model_validate(existing_config)

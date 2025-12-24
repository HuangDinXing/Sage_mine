#!/usr/bin/env python3

from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from agents.mistakes_analysis.rule_parser import (
    parse_rules,
    parse_rules_from_string,
)
from containers import ApplicationContainer
from dependencies.auth import CurrentUser
from dependencies.database import get_db_session_dependency
from models.base import (
    ApiKeyUpdate,
    APIResponse,
    Language,
    UserConfigResponse,
    UserConfigUpdate,
)
from models.rules import Rule
from services.user_config_service import UserConfigService

router = APIRouter(prefix="/user-config", tags=["User Config"])


@inject
def get_user_config_service(
    service: Annotated[
        UserConfigService,
        Depends(Provide[ApplicationContainer.user_config_service]),
    ],
) -> UserConfigService:
    return service


@router.get(
    "",
    response_model=APIResponse[UserConfigResponse],
    status_code=status.HTTP_200_OK,
)
async def get_user_config(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    service: Annotated[UserConfigService, Depends(get_user_config_service)],
) -> APIResponse[UserConfigResponse]:
    config = await service.get_or_create_config(session, current_user.id)

    if config.custom_rules is None or config.custom_rules.strip() == "":
        custom_rules_list: list[Rule] | None = None
    else:
        parsed = parse_rules_from_string(config.custom_rules)
        custom_rules_list = [
            Rule(name=r.name, description=r.description, additional=r.additional)
            for r in parsed
        ]

    config_response = UserConfigResponse(
        id=config.id,
        user_id=config.user_id,
        has_api_key=config.api_key is not None,
        language=Language(config.language),
        custom_rules=custom_rules_list,
        created_at=config.created_at,
        updated_at=config.updated_at,
    )

    return APIResponse.success(
        message="User config retrieved successfully",
        data=config_response,
    )


@router.put(
    "",
    response_model=APIResponse[UserConfigResponse],
    status_code=status.HTTP_200_OK,
)
async def update_user_config(
    config_update: UserConfigUpdate,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    service: Annotated[UserConfigService, Depends(get_user_config_service)],
) -> APIResponse[UserConfigResponse]:
    config = await service.update_config(
        session,
        current_user.id,
        language=config_update.language,
        custom_rules=config_update.custom_rules,
    )

    if config.custom_rules is None or config.custom_rules.strip() == "":
        custom_rules_list: list[Rule] | None = None
    else:
        parsed = parse_rules_from_string(config.custom_rules)
        custom_rules_list = [
            Rule(name=r.name, description=r.description, additional=r.additional)
            for r in parsed
        ]

    config_response = UserConfigResponse(
        id=config.id,
        user_id=config.user_id,
        has_api_key=config.api_key is not None,
        language=Language(config.language),
        custom_rules=custom_rules_list,
        created_at=config.created_at,
        updated_at=config.updated_at,
    )

    return APIResponse.success(
        message="User config updated successfully",
        data=config_response,
    )


@router.put(
    "/api-key",
    response_model=APIResponse[UserConfigResponse],
    status_code=status.HTTP_200_OK,
)
async def update_api_key(
    key_update: ApiKeyUpdate,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    service: Annotated[UserConfigService, Depends(get_user_config_service)],
) -> APIResponse[UserConfigResponse]:
    config = await service.set_api_key(session, current_user.id, key_update.api_key)

    if config.custom_rules is None:
        custom_rules_list: list[Rule] | None = None
    elif config.custom_rules.strip() == "":
        custom_rules_list = []
    else:
        parsed = parse_rules_from_string(config.custom_rules)
        custom_rules_list = [
            Rule(name=r.name, description=r.description, additional=r.additional)
            for r in parsed
        ]

    config_response = UserConfigResponse(
        id=config.id,
        user_id=config.user_id,
        has_api_key=config.api_key is not None,
        language=Language(config.language),
        custom_rules=custom_rules_list,
        created_at=config.created_at,
        updated_at=config.updated_at,
    )

    return APIResponse.success(
        message="API key updated successfully",
        data=config_response,
    )


@router.delete(
    "/api-key",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
async def delete_api_key(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    service: Annotated[UserConfigService, Depends(get_user_config_service)],
) -> APIResponse[None]:
    await service.delete_api_key(session, current_user.id)

    return APIResponse.success(message="API key deleted successfully")


@router.get(
    "/rules/default",
    response_model=APIResponse[list[Rule]],
    status_code=status.HTTP_200_OK,
)
async def get_default_rules() -> APIResponse[list[Rule]]:
    rules = parse_rules()

    response = [
        Rule(name=r.name, description=r.description, additional=r.additional)
        for r in rules
    ]

    return APIResponse.success(message="Default rules retrieved", data=response)


from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from agents.mistakes_analysis.rule_parser import parse_rules
from containers import ApplicationContainer
from dependencies.auth import CurrentUser
from dependencies.database import get_db_session_dependency
from models import (
    Rule,
    UserConfigResponse,
    UserConfigUpdateRequest,
)
from models.base import APIResponse
from services.user_config_service import UserConfigService

router = APIRouter(prefix="/user-config", tags=["User Config"])


@router.get(
    "/",
    response_model=APIResponse[UserConfigResponse],
    status_code=status.HTTP_200_OK,
)
@inject
async def get_user_config(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    service: Annotated[
        UserConfigService,
        Depends(Provide[ApplicationContainer.user_config_service]),
    ],
) -> APIResponse[UserConfigResponse]:
    config_response = await service.get_or_create_config(session, current_user.id)

    return APIResponse.success(
        message="User config retrieved successfully",
        data=config_response,
    )


@router.put(
    "/",
    response_model=APIResponse[UserConfigResponse],
    status_code=status.HTTP_200_OK,
)
@inject
async def update_user_config(
    config_update: UserConfigUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    service: Annotated[
        UserConfigService,
        Depends(Provide[ApplicationContainer.user_config_service]),
    ],
) -> APIResponse[UserConfigResponse]:
    config_response = await service.update_config(
        session,
        current_user.id,
        config_update,
    )

    return APIResponse.success(
        message="User config updated successfully",
        data=config_response,
    )


@router.get(
    "/rules/default/",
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

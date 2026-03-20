from fastapi import APIRouter

from agents.review.rule_parser import parse_rules
from dependencies.auth import CurrentUser
from dependencies.services import UserConfigServiceDep
from schemas import (
    Rule,
    UserConfigResponse,
    UserConfigUpdateRequest,
)
from schemas.base import APIResponse

router = APIRouter(prefix="/user-config", tags=["User Config"])


@router.get(
    "/",
    response_model=APIResponse[UserConfigResponse],
)
async def get_user_config(
    current_user: CurrentUser,
    service: UserConfigServiceDep,
) -> APIResponse[UserConfigResponse]:
    config_response = await service.get_or_create_config(current_user.id)

    return APIResponse.success(
        message="User config retrieved successfully",
        data=config_response,
    )


@router.put(
    "/",
    response_model=APIResponse[UserConfigResponse],
)
async def upsert_user_config(
    config_update: UserConfigUpdateRequest,
    current_user: CurrentUser,
    service: UserConfigServiceDep,
) -> APIResponse[UserConfigResponse]:
    config_response = await service.upsert_config(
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
)
async def get_default_rules() -> APIResponse[list[Rule]]:
    return APIResponse.success(message="Default rules retrieved", data=parse_rules())

"""Router for user configuration management."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies.auth import CurrentUser
from dependencies.database import get_db_session_dependency
from models.base import APIResponse, UserConfigResponse, UserConfigUpdate
from services.user_config_service import UserConfigService

router = APIRouter(prefix="/user-config", tags=["User Config"])


def get_user_config_service(
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
) -> UserConfigService:
    return UserConfigService(session)


@router.get(
    "",
    response_model=APIResponse[UserConfigResponse],
    status_code=status.HTTP_200_OK,
)
async def get_user_config(
    current_user: CurrentUser,
    service: Annotated[UserConfigService, Depends(get_user_config_service)],
) -> APIResponse[UserConfigResponse]:
    config = await service.get_or_create_config(current_user.id)

    config_response = UserConfigResponse(
        id=config.id,
        user_id=config.user_id,
        has_api_key=config.api_key is not None,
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
    service: Annotated[UserConfigService, Depends(get_user_config_service)],
) -> APIResponse[UserConfigResponse]:
    config = await service.update_api_key(current_user.id, config_update.api_key)

    config_response = UserConfigResponse(
        id=config.id,
        user_id=config.user_id,
        has_api_key=True,
        created_at=config.created_at,
        updated_at=config.updated_at,
    )

    return APIResponse.success(
        message="API key updated successfully",
        data=config_response,
    )


@router.delete(
    "",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
async def delete_user_config(
    current_user: CurrentUser,
    service: Annotated[UserConfigService, Depends(get_user_config_service)],
) -> APIResponse[None]:
    await service.delete_api_key(current_user.id)

    return APIResponse.success(message="API key deleted successfully")

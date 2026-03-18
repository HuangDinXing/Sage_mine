from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends

from containers import ApplicationContainer
from dependencies.auth import CurrentUser
from dependencies.database import DbSession
from models import AffiliationResponse, AffiliationUpdateRequest
from models.base import APIResponse
from services.affiliation_service import AffiliationService

router = APIRouter(prefix="/users/me/affiliation", tags=["User Affiliation"])


@router.get(
    "/",
    response_model=APIResponse[AffiliationResponse],
)
@inject
async def get_affiliation(
    current_user: CurrentUser,
    session: DbSession,
    service: Annotated[
        AffiliationService,
        Depends(Provide[ApplicationContainer.affiliation_service]),
    ],
) -> APIResponse[AffiliationResponse]:
    affiliation = await service.get_affiliation(session, current_user.id)

    return APIResponse.success(
        message="Affiliation retrieved successfully",
        data=affiliation,
    )


@router.put(
    "/",
    response_model=APIResponse[AffiliationResponse],
)
@inject
async def upsert_affiliation(
    affiliation_update: AffiliationUpdateRequest,
    current_user: CurrentUser,
    session: DbSession,
    service: Annotated[
        AffiliationService,
        Depends(Provide[ApplicationContainer.affiliation_service]),
    ],
) -> APIResponse[AffiliationResponse]:
    affiliation = await service.upsert_affiliation(
        session,
        current_user.id,
        affiliation_update,
    )

    return APIResponse.success(
        message="Affiliation updated successfully",
        data=affiliation,
    )

from fastapi import APIRouter

from dependencies.auth import CurrentUser
from dependencies.services import AffiliationServiceDep
from schemas import AffiliationResponse, AffiliationUpdateRequest
from schemas.base import APIResponse

router = APIRouter(prefix="/users/me/affiliation", tags=["User Affiliation"])


@router.get(
    "/",
    response_model=APIResponse[AffiliationResponse],
)
async def get_affiliation(
    current_user: CurrentUser,
    service: AffiliationServiceDep,
) -> APIResponse[AffiliationResponse]:
    affiliation = await service.get_affiliation(current_user.id)

    return APIResponse.success(
        message="Affiliation retrieved successfully",
        data=affiliation,
    )


@router.put(
    "/",
    response_model=APIResponse[AffiliationResponse],
)
async def upsert_affiliation(
    affiliation_update: AffiliationUpdateRequest,
    current_user: CurrentUser,
    service: AffiliationServiceDep,
) -> APIResponse[AffiliationResponse]:
    affiliation = await service.upsert_affiliation(
        current_user.id,
        affiliation_update,
    )

    return APIResponse.success(
        message="Affiliation updated successfully",
        data=affiliation,
    )

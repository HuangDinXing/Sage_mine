from uuid import UUID

from dependency_injector.wiring import inject
from fastapi import APIRouter, HTTPException, status

from dependencies.auth import CurrentUser
from dependencies.services import ReviewServiceDepend
from models.base import APIResponse
from models.review_task import ReviewTaskResult, ReviewTaskStatus
from utils.background_tasks import BackgroundTaskSet

router = APIRouter(prefix="/theses", tags=["thesis-analysis"])

_review_tasks = BackgroundTaskSet()


@router.post(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[ReviewTaskResult],
    status_code=status.HTTP_202_ACCEPTED,
)
@inject
async def review(
    thesis_id: UUID,
    current_user: CurrentUser,
    review_service: ReviewServiceDepend,
) -> APIResponse[None]:
    _review_tasks.create(
        review_service.trigger_review(
            thesis_id=thesis_id,
            user_id=current_user.id,
        ),
    )

    return APIResponse.success(message="Review triggered, running in background")


@router.get(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[ReviewTaskResult],
)
@inject
async def get_review(
    thesis_id: UUID,
    current_user: CurrentUser,
    review_service: ReviewServiceDepend,
) -> APIResponse[ReviewTaskResult]:
    result = await review_service.get_review(
        thesis_id,
        current_user.id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thesis not found or not yet reviewed",
        )

    return APIResponse.success(
        message=ReviewTaskStatus(result.status).display_message,
        data=result,
    )


@router.delete(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[None],
)
@inject
async def delete_review(
    thesis_id: UUID,
    current_user: CurrentUser,
    review_service: ReviewServiceDepend,
) -> APIResponse[None]:
    deleted = await review_service.delete_review(
        thesis_id,
        current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thesis not found or no review result",
        )

    return APIResponse.success(message="Review result deleted")

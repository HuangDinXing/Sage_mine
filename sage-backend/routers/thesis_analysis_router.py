from uuid import UUID

from dependency_injector.wiring import inject
from fastapi import APIRouter, HTTPException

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
    status_code=202,
)
@inject
async def trigger_thesis_review(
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

    return APIResponse.success(message="分析已觸發,正在背景執行")


@router.get(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[ReviewTaskResult],
)
@inject
async def get_thesis_review_result(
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
            status_code=404,
            detail="論文不存在或尚未進行分析",
        )

    return APIResponse.success(
        message=ReviewTaskStatus(result.status).display_message,
        data=result,
    )


@router.delete(
    "/{thesis_id}/analysis/",
    response_model=APIResponse[None],
    status_code=200,
)
@inject
async def delete_thesis_review_result(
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
            status_code=404,
            detail="論文不存在或無分析結果",
        )

    return APIResponse.success(message="分析結果已刪除")

from uuid import UUID

import structlog

from agents.review.review_task_runner import ReviewTaskRunner
from core.uow import UnitOfWork
from db.database import Database
from schemas.review_task import (
    ReviewTaskResult,
    ReviewTaskUpdateData,
)
from schemas.review_task.review_task import ReviewTaskStatus

logger = structlog.get_logger()


class ReviewService:
    def __init__(
        self,
        database: Database,
        runner: ReviewTaskRunner,
    ):
        self._database = database
        self._runner = runner

    async def trigger_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        try:
            await self._verify_thesis_ownership(thesis_id, user_id)

            await self._runner.dispatch(thesis_id=thesis_id, user_id=user_id)
        except Exception as e:
            logger.exception(
                "trigger_review_failed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
                error=str(e),
            )

            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                await uow.review_tasks.update(
                    ReviewTaskUpdateData(
                        thesis_id=thesis_id,
                        status=ReviewTaskStatus.FAILED,
                        error_message=str(e),
                    ),
                )

    async def stop_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ReviewTaskResult | None:
        if not await self._thesis_belongs_to_user(thesis_id, user_id):
            return None

        return await self._runner.request_cancel(thesis_id, intent="stop")

    async def pause_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ReviewTaskResult | None:
        if not await self._thesis_belongs_to_user(thesis_id, user_id):
            return None

        return await self._runner.request_cancel(thesis_id, intent="pause")

    async def get_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ReviewTaskResult | None:
        if not await self._thesis_belongs_to_user(thesis_id, user_id):
            return None

        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)

        return ReviewTaskResult.model_validate(task) if task else None

    async def delete_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> bool:
        if not await self._thesis_belongs_to_user(thesis_id, user_id):
            return False

        return await self._runner.forget(thesis_id)

    async def _verify_thesis_ownership(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            if not await uow.theses.exists_by_id_and_user(thesis_id, user_id):
                msg = (
                    f"Thesis {thesis_id} not found or does not belong to user {user_id}"
                )
                raise ValueError(msg)

    async def _thesis_belongs_to_user(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> bool:
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            return await uow.theses.exists_by_id_and_user(thesis_id, user_id)

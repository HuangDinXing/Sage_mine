import asyncio
from uuid import UUID

import structlog

from agents.review.pure_llm_reviewer import PureLLMReviewer
from agents.review.review_orchestrator import ReviewOrchestrator
from core.uow import UnitOfWork
from db.database import Database
from schemas import ThesisResponse
from schemas.review_task import (
    ReviewTaskCreateData,
    ReviewTaskResult,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)
from services.user_config_service import UserConfigService
from utils import Config

logger = structlog.get_logger()


class ReviewService:
    def __init__(
        self,
        database: Database,
        review_orchestrator: ReviewOrchestrator,
        pure_llm_reviewer: PureLLMReviewer,
        config: Config,
    ):
        self._database = database
        self._review_orchestrator = review_orchestrator
        self._pure_llm_reviewer = pure_llm_reviewer
        self._config = config

    async def trigger_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        try:
            await self._verify_thesis_ownership(thesis_id, user_id)

            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                task = await uow.review_tasks.get_by_thesis_id(thesis_id)

                if task is None:
                    create_data = ReviewTaskCreateData(thesis_id=thesis_id)
                    task = await uow.review_tasks.create(create_data)

                if task.status == ReviewTaskStatus.PROCESSING:
                    logger.warning(
                        "review_already_in_progress",
                        thesis_id=str(thesis_id),
                        user_id=str(user_id),
                    )
                    return

                update_data = ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=ReviewTaskStatus.PROCESSING,
                    result=None,
                    error_message=None,
                )
                await uow.review_tasks.update(update_data)

            await self._run_review(thesis_id, user_id)
        except Exception as e:
            logger.exception(
                "trigger_review_failed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
                error=str(e),
            )
            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                update_data = ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=ReviewTaskStatus.FAILED,
                    error_message=str(e),
                )
                await uow.review_tasks.update(update_data)

    async def get_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ReviewTaskResult | None:
        thesis_exists = await self._thesis_belongs_to_user(thesis_id, user_id)
        if not thesis_exists:
            return None

        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)

        if task is None:
            return None

        return ReviewTaskResult.model_validate(task)

    async def delete_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> bool:
        thesis_exists = await self._thesis_belongs_to_user(thesis_id, user_id)
        if not thesis_exists:
            return False

        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            return await uow.review_tasks.delete_by_thesis_id(thesis_id)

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

    async def _run_review(self, thesis_id: UUID, user_id: UUID) -> None:
        try:
            await self._execute_review(thesis_id, user_id)
            logger.info(
                "review_completed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
            )
        except Exception as e:
            logger.exception(
                "review_execution_failed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
                error=str(e),
            )
            await self._update_task(
                data=ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=ReviewTaskStatus.FAILED,
                    error_message=str(e),
                ),
            )

    async def _execute_review(self, thesis_id: UUID, user_id: UUID) -> None:
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            db_thesis = await uow.theses.get_by_id(thesis_id)

            if db_thesis is None:
                msg = f"Thesis {thesis_id} not found"
                raise ValueError(msg)

            thesis = ThesisResponse.model_validate(
                db_thesis,
                from_attributes=True,
            )

            user_config_service = UserConfigService(uow)
            user_config = await user_config_service.get_or_create_config(user_id)

        agent_issues, pure_llm_issues = await asyncio.gather(
            self._review_orchestrator.ainvoke(thesis=thesis, user_config=user_config),
            self._pure_llm_reviewer.ainvoke(thesis=thesis, user_config=user_config),
        )
        issues = (
            [i.model_copy(update={"source": "agent"}) for i in agent_issues]
            + [i.model_copy(update={"source": "pure_llm"}) for i in pure_llm_issues]
        )

        await self._update_task(
            data=ReviewTaskUpdateData(
                thesis_id=thesis_id,
                status=ReviewTaskStatus.COMPLETED,
                result=issues,
            ),
        )

    async def _update_task(
        self,
        data: ReviewTaskUpdateData,
    ) -> None:
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            await uow.review_tasks.update(data)

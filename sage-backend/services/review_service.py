from uuid import UUID

from agents.common.context import AgentContext
from agents.review.reviewer import Reviewer
from db.database import Database
from models import ThesisResponse
from models.review_task import (
    ReviewTaskCreateData,
    ReviewTaskResult,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)
from repositories.review_task_repository import ReviewTaskRepository
from repositories.thesis_repository import ThesisRepository
from services.user_config_service import UserConfigService
from utils import Config
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ReviewService:
    def __init__(
        self,
        database: Database,
        reviewer: Reviewer,
        config: Config,
        user_config_service: UserConfigService,
    ):
        self._database = database
        self._reviewer = reviewer
        self._config = config
        self._user_config_service = user_config_service

    async def _verify_thesis_ownership(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        async with self._database.get_session() as session:
            thesis_repo = ThesisRepository(session)
            thesis = await thesis_repo.get_by_id_and_user(thesis_id, user_id)
            if thesis is None:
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
            thesis_repo = ThesisRepository(session)
            thesis = await thesis_repo.get_by_id_and_user(thesis_id, user_id)

        return thesis is not None

    async def trigger_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        try:
            await self._verify_thesis_ownership(thesis_id, user_id)

            async with self._database.get_session() as session:
                review_repo = ReviewTaskRepository(session)
                task = await review_repo.get_by_thesis_id(thesis_id)

                if task is None:
                    create_data = ReviewTaskCreateData(thesis_id=thesis_id)
                    task = await review_repo.create(create_data)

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
                await review_repo.update_status(update_data)

            await self._run_review(thesis_id, user_id)
        except Exception as e:
            logger.exception(
                "trigger_review_failed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
                error=str(e),
            )
            async with self._database.get_session() as session:
                review_repo = ReviewTaskRepository(session)
                update_data = ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=ReviewTaskStatus.FAILED,
                    error_message=str(e),
                )
                await review_repo.update_status(update_data)

    async def get_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ReviewTaskResult | None:
        thesis_exists = await self._thesis_belongs_to_user(thesis_id, user_id)
        if not thesis_exists:
            return None

        task = None

        async with self._database.get_session() as session:
            review_repo = ReviewTaskRepository(session)
            task = await review_repo.get_by_thesis_id(thesis_id)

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
            review_repo = ReviewTaskRepository(session)
            return await review_repo.delete_by_thesis_id(thesis_id)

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
            thesis_repo = ThesisRepository(session)
            db_thesis = await thesis_repo.get_by_id(thesis_id)

            if db_thesis is None:
                msg = f"Thesis {thesis_id} not found"
                raise ValueError(msg)

            thesis = ThesisResponse.model_validate(
                db_thesis,
                from_attributes=True,
            )

            user_config = await self._user_config_service.get_or_create_config(
                session=session,
                user_id=user_id,
            )

        issues = await self._reviewer.ainvoke(
            context=AgentContext(
                thesis=thesis,
                user_config=user_config,
            ),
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
            repo = ReviewTaskRepository(session)
            await repo.update_status(data)

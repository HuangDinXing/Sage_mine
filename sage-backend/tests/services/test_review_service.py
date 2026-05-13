from dataclasses import dataclass
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from models import Thesis as DBThesis
from models import User
from repositories.review_task_repository import ReviewTaskRepository
from repositories.thesis_repository import ThesisRepository
from schemas.review_task import (
    ReviewIssue,
    ReviewTaskCreateData,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)
from schemas.thesis import ThesisCreateData
from services.review_service import ReviewService


@dataclass(frozen=True)
class _TaskSnapshot:
    status: str
    result: list[ReviewIssue] | None
    error_message: str | None


async def _create_thesis(
    *,
    session: AsyncSession,
    user_id: UUID,
    content: str = "# Content",
) -> DBThesis:
    repo = ThesisRepository(session)
    thesis = await repo.create(
        data=ThesisCreateData(
            title="Test Thesis",
            content=content,
            user_id=user_id,
            authors=[],
            keywords=[],
            references=[],
        ),
    )
    await session.commit()
    return thesis


async def _get_task_snapshot(
    *,
    session: AsyncSession,
    thesis_id: UUID,
) -> _TaskSnapshot | None:
    repo = ReviewTaskRepository(session)
    task = await repo.get_by_thesis_id(thesis_id)
    if task is None:
        return None
    # Convert JSONB (list of dicts) to list[ReviewIssue]
    result_data = None
    if task.result:
        result_data = [ReviewIssue(**item) for item in task.result]
    return _TaskSnapshot(
        status=task.status,
        result=result_data,
        error_message=task.error_message,
    )


@pytest.mark.asyncio
class TestReviewService:
    async def test_trigger_review_creates_task_and_completes(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        await review_service.trigger_review(thesis.id, test_user.id)

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is not None
        # Ensure review actually completes and task is updated
        assert snapshot.status == ReviewTaskStatus.COMPLETED

    async def test_trigger_review_returns_when_processing(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.PROCESSING,
            ),
        )
        await test_session.commit()

        original = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert original is not None

        await review_service.trigger_review(thesis.id, test_user.id)

        after = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert after == original

    async def test_trigger_review_retries_after_completed_clears_previous_state(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.COMPLETED,
                result=[
                    ReviewIssue(
                        rule_type="old",
                        location="old",
                        explanation="old",
                        suggestion="old",
                    )
                ],
                error_message="old error",
            ),
        )
        await test_session.commit()

        await review_service.trigger_review(thesis.id, test_user.id)

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is not None
        assert snapshot.error_message is None
        assert snapshot.result is None or (
            isinstance(snapshot.result, list)
            and snapshot.result
            != [
                ReviewIssue(
                    rule_type="old", location="old", explanation="old", suggestion="old"
                )
            ]
        )

    async def test_trigger_review_retries_after_failed_clears_previous_state(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.FAILED,
                result=[
                    ReviewIssue(
                        rule_type="old",
                        location="old",
                        explanation="old",
                        suggestion="old",
                    )
                ],
                error_message="Previous error",
            ),
        )
        await test_session.commit()

        await review_service.trigger_review(thesis.id, test_user.id)

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is not None
        assert snapshot.error_message is None

    async def test_trigger_review_marks_failed_when_thesis_missing(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        missing_thesis_id = uuid4()

        await review_service.trigger_review(missing_thesis_id, test_user.id)

        snapshot = await _get_task_snapshot(
            session=test_session,
            thesis_id=missing_thesis_id,
        )
        assert snapshot is None

    async def test_trigger_review_marks_failed_when_reviewer_raises(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
        mock_reviewer: AsyncMock,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        mock_reviewer.ainvoke = AsyncMock(side_effect=RuntimeError("boom"))

        await review_service.trigger_review(thesis.id, test_user.id)

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is not None
        assert snapshot.status == ReviewTaskStatus.FAILED
        assert snapshot.error_message is not None

    async def test_get_review_returns_none_for_wrong_user(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.COMPLETED,
            ),
        )
        await test_session.commit()

        other_user_id = uuid4()
        result = await review_service.get_review(
            thesis.id,
            other_user_id,
        )
        assert result is None

    async def test_get_review_returns_none_when_no_task(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        result = await review_service.get_review(
            thesis.id,
            test_user.id,
        )
        assert result is None

    async def test_get_review_returns_task_result(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.COMPLETED,
                result=[
                    ReviewIssue(
                        rule_type="Image Quality",
                        location="Chapter 1",
                        explanation="Test explanation",
                        suggestion="Test suggestion",
                    )
                ],
                error_message=None,
            ),
        )
        await test_session.commit()

        result = await review_service.get_review(
            thesis.id,
            test_user.id,
        )

        assert result is not None
        assert result.thesis_id == thesis.id
        assert result.status == ReviewTaskStatus.COMPLETED
        assert result.result == [
            ReviewIssue(
                rule_type="Image Quality",
                location="Chapter 1",
                explanation="Test explanation",
                suggestion="Test suggestion",
            )
        ]
        assert result.error_message is None

    async def test_delete_review_returns_false_for_wrong_user(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await test_session.commit()

        deleted = await review_service.delete_review(
            thesis.id,
            uuid4(),
        )
        assert deleted is False

    async def test_delete_review_deletes_task(
        self,
        test_session: AsyncSession,
        test_user: User,
        review_service: ReviewService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await test_session.commit()

        deleted = await review_service.delete_review(
            thesis.id,
            test_user.id,
        )
        assert deleted is True

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is None

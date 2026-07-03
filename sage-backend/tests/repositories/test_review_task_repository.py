from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models import Thesis
from repositories.review_task_repository import ReviewTaskRepository
from schemas.review_task import (
    ReviewTaskCreateData,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)
from schemas.review_task.review_issue import ReviewIssue


@pytest.mark.asyncio
class TestReviewTaskRepository:
    async def test_create_review_task(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)

        task = await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        assert task.id is not None
        assert task.thesis_id == test_thesis.id
        assert task.status == "pending"
        assert task.result is None
        assert task.error_message is None
        assert task.created_at is not None

    async def test_get_by_thesis_id_existing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)

        created_task = await repo.create(
            data=ReviewTaskCreateData(thesis_id=test_thesis.id),
        )
        await test_session.commit()

        retrieved_task = await repo.get_by_thesis_id(test_thesis.id)

        assert retrieved_task is not None
        assert retrieved_task.id == created_task.id
        assert retrieved_task.thesis_id == test_thesis.id

    async def test_get_by_thesis_id_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        repo = ReviewTaskRepository(test_session)
        non_existing_id = uuid4()

        task = await repo.get_by_thesis_id(non_existing_id)

        assert task is None

    async def test_get_by_id_existing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)

        created_task = await repo.create(
            data=ReviewTaskCreateData(thesis_id=test_thesis.id),
        )
        await test_session.commit()

        retrieved_task = await repo.get_by_id(created_task.id)

        assert retrieved_task is not None
        assert retrieved_task.id == created_task.id

    async def test_get_by_id_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        repo = ReviewTaskRepository(test_session)
        non_existing_id = uuid4()

        task = await repo.get_by_id(non_existing_id)

        assert task is None

    async def test_update_to_processing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)

        await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        updated_task = await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=test_thesis.id,
                status=ReviewTaskStatus.PROCESSING,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == ReviewTaskStatus.PROCESSING.value

    async def test_update_to_completed(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)
        result_report: list[ReviewIssue] = []

        await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        updated_task = await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=test_thesis.id,
                status=ReviewTaskStatus.COMPLETED,
                result=result_report,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == ReviewTaskStatus.COMPLETED.value
        assert updated_task.result == [m.model_dump() for m in result_report]

    async def test_update_to_failed(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)
        error_msg = "Analysis failed"

        await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        updated_task = await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=test_thesis.id,
                status=ReviewTaskStatus.FAILED,
                error_message=error_msg,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == ReviewTaskStatus.FAILED.value
        assert updated_task.error_message == error_msg

    async def test_update_clears_previous_values(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)

        await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=test_thesis.id,
                status=ReviewTaskStatus.COMPLETED,
                result=[],
            ),
        )
        await test_session.commit()

        updated_task = await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=test_thesis.id,
                status=ReviewTaskStatus.PROCESSING,
                result=None,
                error_message=None,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == ReviewTaskStatus.PROCESSING.value
        assert updated_task.result is None
        assert updated_task.error_message is None

    async def test_update_omitted_fields_keep_previous_values(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)
        issue = ReviewIssue(
            rule_type="rule",
            location="location",
            explanation="explanation",
            suggestion="suggestion",
        )

        await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=test_thesis.id,
                status=ReviewTaskStatus.PROCESSING,
                result=[issue],
                error_message="stale error",
            ),
        )
        await test_session.commit()

        updated_task = await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=test_thesis.id,
                status=ReviewTaskStatus.PAUSED,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == ReviewTaskStatus.PAUSED.value
        assert updated_task.result == [issue.model_dump()]
        assert updated_task.error_message == "stale error"

    async def test_update_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        repo = ReviewTaskRepository(test_session)
        non_existing_id = uuid4()

        updated_task = await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=non_existing_id,
                status=ReviewTaskStatus.PROCESSING,
            ),
        )

        assert updated_task is None

    async def test_delete_by_thesis_id_existing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)

        await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        deleted = await repo.delete_by_thesis_id(test_thesis.id)
        await test_session.commit()

        assert deleted is True

        task = await repo.get_by_thesis_id(test_thesis.id)
        assert task is None

    async def test_delete_by_thesis_id_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        repo = ReviewTaskRepository(test_session)
        non_existing_id = uuid4()

        deleted = await repo.delete_by_thesis_id(non_existing_id)

        assert deleted is False

    async def test_unique_thesis_id_constraint(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = ReviewTaskRepository(test_session)

        await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        async def create_duplicate() -> None:
            await repo.create(data=ReviewTaskCreateData(thesis_id=test_thesis.id))
            await test_session.commit()

        with pytest.raises(IntegrityError):
            await create_duplicate()

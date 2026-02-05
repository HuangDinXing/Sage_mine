from typing import TYPE_CHECKING
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models.analysis_task import (
    AnalysisTaskCreateData,
    AnalysisTaskStatus,
    AnalysisTaskUpdateData,
)
from models.db import Thesis
from repositories.analysis_task_repository import AnalysisTaskRepository

if TYPE_CHECKING:
    from models.analysis_task.thesis_mistake import ThesisMistake


@pytest.mark.asyncio
class TestAnalysisTaskRepository:
    async def test_create_analysis_task(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)

        task = await repo.create(data=AnalysisTaskCreateData(thesis_id=test_thesis.id))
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
        repo = AnalysisTaskRepository(test_session)

        created_task = await repo.create(
            data=AnalysisTaskCreateData(thesis_id=test_thesis.id),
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
        repo = AnalysisTaskRepository(test_session)
        non_existing_id = uuid4()

        task = await repo.get_by_thesis_id(non_existing_id)

        assert task is None

    async def test_get_by_id_existing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)

        created_task = await repo.create(
            data=AnalysisTaskCreateData(thesis_id=test_thesis.id),
        )
        await test_session.commit()

        retrieved_task = await repo.get_by_id(created_task.id)

        assert retrieved_task is not None
        assert retrieved_task.id == created_task.id

    async def test_get_by_id_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)
        non_existing_id = uuid4()

        task = await repo.get_by_id(non_existing_id)

        assert task is None

    async def test_update_status_to_processing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)

        await repo.create(data=AnalysisTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        updated_task = await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=test_thesis.id,
                status=AnalysisTaskStatus.PROCESSING,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == AnalysisTaskStatus.PROCESSING.value

    async def test_update_status_to_completed(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)
        result_report: list[ThesisMistake] = []

        await repo.create(data=AnalysisTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        updated_task = await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=test_thesis.id,
                status=AnalysisTaskStatus.COMPLETED,
                result=result_report,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == AnalysisTaskStatus.COMPLETED.value
        assert updated_task.result == [m.model_dump() for m in result_report]

    async def test_update_status_to_failed(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)
        error_msg = "Analysis failed"

        await repo.create(data=AnalysisTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        updated_task = await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=test_thesis.id,
                status=AnalysisTaskStatus.FAILED,
                error_message=error_msg,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == AnalysisTaskStatus.FAILED.value
        assert updated_task.error_message == error_msg

    async def test_update_status_clears_previous_values(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)

        await repo.create(data=AnalysisTaskCreateData(thesis_id=test_thesis.id))
        await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=test_thesis.id,
                status=AnalysisTaskStatus.COMPLETED,
                result=[],
            ),
        )
        await test_session.commit()

        updated_task = await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=test_thesis.id,
                status=AnalysisTaskStatus.PROCESSING,
                result=None,
                error_message=None,
            ),
        )
        await test_session.commit()

        assert updated_task is not None
        assert updated_task.status == AnalysisTaskStatus.PROCESSING.value
        assert updated_task.result is None
        assert updated_task.error_message is None

    async def test_update_status_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)
        non_existing_id = uuid4()

        updated_task = await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=non_existing_id,
                status=AnalysisTaskStatus.PROCESSING,
            ),
        )

        assert updated_task is None

    async def test_delete_by_thesis_id_existing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)

        await repo.create(data=AnalysisTaskCreateData(thesis_id=test_thesis.id))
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
        repo = AnalysisTaskRepository(test_session)
        non_existing_id = uuid4()

        deleted = await repo.delete_by_thesis_id(non_existing_id)

        assert deleted is False

    async def test_unique_thesis_id_constraint(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        repo = AnalysisTaskRepository(test_session)

        await repo.create(data=AnalysisTaskCreateData(thesis_id=test_thesis.id))
        await test_session.commit()

        async def create_duplicate() -> None:
            await repo.create(data=AnalysisTaskCreateData(thesis_id=test_thesis.id))
            await test_session.commit()

        with pytest.raises(IntegrityError):
            await create_duplicate()

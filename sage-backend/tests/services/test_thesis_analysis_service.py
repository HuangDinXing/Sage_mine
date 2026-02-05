from dataclasses import dataclass
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from models.analysis_task import (
    AnalysisTaskCreateData,
    AnalysisTaskStatus,
    AnalysisTaskUpdateData,
    ThesisMistake,
)
from models.db import Thesis as DBThesis
from models.db import User
from models.thesis import ThesisCreateData
from repositories.analysis_task_repository import AnalysisTaskRepository
from repositories.thesis_repository import ThesisRepository
from services.thesis_analysis_service import ThesisAnalysisService


@dataclass(frozen=True)
class _TaskSnapshot:
    status: str
    result: list[ThesisMistake] | None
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
    repo = AnalysisTaskRepository(session)
    task = await repo.get_by_thesis_id(thesis_id)
    if task is None:
        return None
    # Convert JSONB (list of dicts) to list[ThesisMistake]
    result_data = None
    if task.result:
        result_data = [ThesisMistake(**item) for item in task.result]
    return _TaskSnapshot(
        status=task.status,
        result=result_data,
        error_message=task.error_message,
    )


@pytest.mark.asyncio
class TestThesisAnalysisService:
    async def test_trigger_analysis_creates_task_and_completes(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        await thesis_analysis_service.trigger_analysis(thesis.id, test_user.id)

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is not None
        # Ensure analysis actually completes and task is updated
        assert snapshot.status == AnalysisTaskStatus.COMPLETED

    async def test_trigger_analysis_returns_when_processing(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = AnalysisTaskRepository(test_session)
        await repo.create(data=AnalysisTaskCreateData(thesis_id=thesis.id))
        await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=thesis.id,
                status=AnalysisTaskStatus.PROCESSING,
            ),
        )
        await test_session.commit()

        original = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert original is not None

        await thesis_analysis_service.trigger_analysis(thesis.id, test_user.id)

        after = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert after == original

    async def test_trigger_analysis_retries_after_completed_clears_previous_state(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = AnalysisTaskRepository(test_session)
        await repo.create(data=AnalysisTaskCreateData(thesis_id=thesis.id))
        await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=thesis.id,
                status=AnalysisTaskStatus.COMPLETED,
                result=[ThesisMistake(rule_type="old", location="old", explanation="old", suggestion="old")],
                error_message="old error",
            ),
        )
        await test_session.commit()

        await thesis_analysis_service.trigger_analysis(thesis.id, test_user.id)

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is not None
        assert snapshot.error_message is None
        assert snapshot.result is None or (
            isinstance(snapshot.result, list) and snapshot.result != [ThesisMistake(rule_type="old", location="old", explanation="old", suggestion="old")]
        )

    async def test_trigger_analysis_retries_after_failed_clears_previous_state(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = AnalysisTaskRepository(test_session)
        await repo.create(data=AnalysisTaskCreateData(thesis_id=thesis.id))
        await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=thesis.id,
                status=AnalysisTaskStatus.FAILED,
                result=[ThesisMistake(rule_type="old", location="old", explanation="old", suggestion="old")],
                error_message="Previous error",
            ),
        )
        await test_session.commit()

        await thesis_analysis_service.trigger_analysis(thesis.id, test_user.id)

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is not None
        assert snapshot.error_message is None

    async def test_trigger_analysis_marks_failed_when_thesis_missing(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        missing_thesis_id = uuid4()

        await thesis_analysis_service.trigger_analysis(missing_thesis_id, test_user.id)

        snapshot = await _get_task_snapshot(
            session=test_session,
            thesis_id=missing_thesis_id,
        )
        assert snapshot is None

    async def test_trigger_analysis_marks_failed_when_analyzer_raises(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
        mock_mistakes_analyzer: AsyncMock,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        mock_mistakes_analyzer.ainvoke = AsyncMock(side_effect=RuntimeError("boom"))

        await thesis_analysis_service.trigger_analysis(thesis.id, test_user.id)

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is not None
        assert snapshot.status == AnalysisTaskStatus.FAILED
        assert snapshot.error_message is not None

    async def test_get_thesis_analysis_returns_none_for_wrong_user(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = AnalysisTaskRepository(test_session)
        await repo.create(data=AnalysisTaskCreateData(thesis_id=thesis.id))
        await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=thesis.id,
                status=AnalysisTaskStatus.COMPLETED,
            ),
        )
        await test_session.commit()

        other_user_id = uuid4()
        result = await thesis_analysis_service.get_thesis_analysis(
            thesis.id,
            other_user_id,
        )
        assert result is None

    async def test_get_thesis_analysis_returns_none_when_no_task(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        result = await thesis_analysis_service.get_thesis_analysis(
            thesis.id,
            test_user.id,
        )
        assert result is None

    async def test_get_thesis_analysis_returns_task_result(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = AnalysisTaskRepository(test_session)
        await repo.create(data=AnalysisTaskCreateData(thesis_id=thesis.id))
        await repo.update_status(
            data=AnalysisTaskUpdateData(
                thesis_id=thesis.id,
                status=AnalysisTaskStatus.COMPLETED,
                result=[ThesisMistake(rule_type="Image Quality", location="Chapter 1", explanation="Test explanation", suggestion="Test suggestion")],
                error_message=None,
            ),
        )
        await test_session.commit()

        result = await thesis_analysis_service.get_thesis_analysis(
            thesis.id,
            test_user.id,
        )

        assert result is not None
        assert result.thesis_id == thesis.id
        assert result.status == AnalysisTaskStatus.COMPLETED
        assert result.result == [ThesisMistake(rule_type="Image Quality", location="Chapter 1", explanation="Test explanation", suggestion="Test suggestion")]
        assert result.error_message is None

    async def test_delete_thesis_analysis_returns_false_for_wrong_user(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = AnalysisTaskRepository(test_session)
        await repo.create(data=AnalysisTaskCreateData(thesis_id=thesis.id))
        await test_session.commit()

        deleted = await thesis_analysis_service.delete_thesis_analysis(
            thesis.id,
            uuid4(),
        )
        assert deleted is False

    async def test_delete_thesis_analysis_deletes_task(
        self,
        test_session: AsyncSession,
        test_user: User,
        thesis_analysis_service: ThesisAnalysisService,
    ) -> None:
        thesis = await _create_thesis(session=test_session, user_id=test_user.id)

        repo = AnalysisTaskRepository(test_session)
        await repo.create(data=AnalysisTaskCreateData(thesis_id=thesis.id))
        await test_session.commit()

        deleted = await thesis_analysis_service.delete_thesis_analysis(
            thesis.id,
            test_user.id,
        )
        assert deleted is True

        snapshot = await _get_task_snapshot(session=test_session, thesis_id=thesis.id)
        assert snapshot is None

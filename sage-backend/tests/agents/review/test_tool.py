"""Tests for the chat-facing review tool's concurrent-review guard."""

import datetime
from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from agents.review.tool import _REVIEW_IN_PROGRESS_MSG, review
from models import User
from repositories.review_task_repository import ReviewTaskRepository
from repositories.thesis_repository import ThesisRepository
from schemas import Language, ReviewerMode
from schemas.review_task import (
    ReviewIssue,
    ReviewTaskCreateData,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)
from schemas.thesis import ThesisCreateData
from schemas.thesis.thesis import ThesisResponse
from schemas.user.user_config import ConversionMode, UserConfigResponse


def _make_user_config(user_id: UUID) -> UserConfigResponse:
    now = datetime.datetime.now(datetime.UTC)
    return UserConfigResponse(
        id=uuid4(),
        user_id=user_id,
        language=Language.EN,
        custom_rules=None,
        provider_config=None,
        conversion_mode=ConversionMode.MINERU_PIPELINE,
        reviewer_mode=ReviewerMode.EXP,
        created_at=now,
        updated_at=now,
    )


async def _create_thesis_response(
    session: AsyncSession,
    user_id: UUID,
) -> ThesisResponse:
    db_thesis = await ThesisRepository(session).create(
        data=ThesisCreateData(
            title="Test Thesis",
            content="# Content",
            user_id=user_id,
            authors=[],
            keywords=[],
            references=[],
        ),
    )
    await session.commit()
    return ThesisResponse.model_validate(db_thesis, from_attributes=True)


def _mock_database(session: AsyncSession) -> MagicMock:
    database = MagicMock()

    @asynccontextmanager
    async def get_session() -> Any:
        yield session

    database.get_session = get_session
    return database


class TestReviewToolGuard:
    async def test_processing_task_blocks_a_second_review(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        thesis = await _create_thesis_response(test_session, test_user.id)
        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.PROCESSING,
            ),
        )
        await test_session.commit()

        orchestrator = MagicMock()
        orchestrator.ainvoke = AsyncMock()

        result = await review(
            thesis,
            _make_user_config(test_user.id),
            review_orchestrator=orchestrator,
            checkpoint_manager=MagicMock(delete_checkpoint=AsyncMock()),
            database=_mock_database(test_session),
        )

        assert result == _REVIEW_IN_PROGRESS_MSG
        orchestrator.ainvoke.assert_not_awaited()

    async def test_runs_review_when_no_task_is_processing(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        thesis = await _create_thesis_response(test_session, test_user.id)

        issue = ReviewIssue(
            rule_type="rule-a",
            location="section 1",
            explanation="violating text",
            suggestion="fix it",
        )
        orchestrator = MagicMock()
        orchestrator.ainvoke = AsyncMock(return_value=[issue])
        checkpoint_manager = MagicMock(delete_checkpoint=AsyncMock())

        result = await review(
            thesis,
            _make_user_config(test_user.id),
            review_orchestrator=orchestrator,
            checkpoint_manager=checkpoint_manager,
            database=_mock_database(test_session),
        )

        assert "rule-a" in result
        orchestrator.ainvoke.assert_awaited_once()
        # The inline run's throwaway checkpoint thread is always cleaned up.
        checkpoint_manager.delete_checkpoint.assert_awaited_once()

    async def test_terminal_task_does_not_block(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        thesis = await _create_thesis_response(test_session, test_user.id)
        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.COMPLETED,
            ),
        )
        await test_session.commit()

        orchestrator = MagicMock()
        orchestrator.ainvoke = AsyncMock(return_value=[])

        result = await review(
            thesis,
            _make_user_config(test_user.id),
            review_orchestrator=orchestrator,
            checkpoint_manager=MagicMock(delete_checkpoint=AsyncMock()),
            database=_mock_database(test_session),
        )

        assert result != _REVIEW_IN_PROGRESS_MSG
        orchestrator.ainvoke.assert_awaited_once()

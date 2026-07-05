"""Tests for the review task lifecycle owned by ReviewTaskRunner.

`test_review_service.py` covers dispatch through the HTTP-facing service;
these tests pin the runner's own state machine: dispatch planning,
cancel intents (stop/pause), orphan settling, shutdown, and progress
clamping across resumes.
"""

import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from agents.review.review_task_runner import ReviewTaskRunner
from models import Thesis as DBThesis
from models import User
from repositories.review_task_repository import ReviewTaskRepository
from repositories.thesis_repository import ThesisRepository
from schemas.review_task import (
    ReviewIssue,
    ReviewProgress,
    ReviewTaskCreateData,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)
from schemas.thesis import ThesisCreateData


def _make_issue(rule_type: str = "rule-a") -> ReviewIssue:
    return ReviewIssue(
        rule_type=rule_type,
        location="section 1",
        explanation="violating text",
        suggestion="fix it",
    )


class _FakeOrchestrator:
    """Scriptable stand-in for ReviewOrchestrator.

    Emits `rules_total`, then one `on_partial` per entry of
    `per_rule_issues`; hangs afterwards when `hang` is set (until the
    runner cancels it), mirroring a rule still mid-flight.
    """

    def __init__(self) -> None:
        self.rules_total = 1
        self.per_rule_issues: list[list[ReviewIssue]] = [[]]
        self.checkpoint_partial: list[ReviewIssue] = []
        self.hang = False
        self.entered = asyncio.Event()

    async def get_partial_result(self, task_id: UUID) -> list[ReviewIssue]:  # noqa: ARG002
        return list(self.checkpoint_partial)

    async def ainvoke(  # noqa: PLR0913
        self,
        *,
        thesis: Any,  # noqa: ARG002
        user_config: Any,  # noqa: ARG002
        task_id: UUID,  # noqa: ARG002
        on_partial: Any,
        on_rules_total: Any = None,
        usage_callback: Any = None,  # noqa: ARG002
    ) -> list[ReviewIssue]:
        if on_rules_total is not None:
            await on_rules_total(self.rules_total)
        for issues in self.per_rule_issues:
            await on_partial(issues)
        self.entered.set()
        if self.hang:
            await asyncio.Event().wait()
        return self.checkpoint_partial + [
            issue for batch in self.per_rule_issues for issue in batch
        ]


@pytest.fixture
def fake_orchestrator() -> _FakeOrchestrator:
    return _FakeOrchestrator()


@pytest.fixture
def runner(
    test_session: AsyncSession,
    fake_orchestrator: _FakeOrchestrator,
) -> ReviewTaskRunner:
    mock_database = MagicMock()

    @asynccontextmanager
    async def mock_get_session() -> Any:
        yield test_session

    mock_database.get_session = mock_get_session

    checkpoint_manager = MagicMock()
    checkpoint_manager.delete_checkpoint = AsyncMock()

    return ReviewTaskRunner(
        database=mock_database,
        review_orchestrator=fake_orchestrator,  # type: ignore[arg-type]
        checkpoint_manager=checkpoint_manager,
    )


async def _create_thesis(session: AsyncSession, user_id: UUID) -> DBThesis:
    thesis = await ThesisRepository(session).create(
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
    return thesis


async def _wait_idle(runner: ReviewTaskRunner) -> None:
    tasks = [entry.task for entry in runner._inflight.values()]  # noqa: SLF001
    if tasks:
        await asyncio.wait(tasks)


class TestPlanDispatch:
    def _plan(self, runner: ReviewTaskRunner, task: Any) -> Any:
        return runner._plan_dispatch(task)  # noqa: SLF001

    def test_paused_carries_result_and_keeps_checkpoint_and_usage(
        self,
        runner: ReviewTaskRunner,
    ) -> None:
        issue = _make_issue().model_dump()
        task = SimpleNamespace(status=ReviewTaskStatus.PAUSED, result=[issue])

        plan = self._plan(runner, task)

        assert plan.carry_result == [_make_issue()]
        assert plan.clear_checkpoint is False
        assert plan.reset_usage is False

    def test_terminal_statuses_clear_checkpoint_and_reset_usage(
        self,
        runner: ReviewTaskRunner,
    ) -> None:
        for status in (
            ReviewTaskStatus.COMPLETED,
            ReviewTaskStatus.FAILED,
            ReviewTaskStatus.STOPPED,
        ):
            plan = self._plan(runner, SimpleNamespace(status=status, result=None))

            assert plan.carry_result is None
            assert plan.clear_checkpoint is True
            assert plan.reset_usage is True

    def test_pending_resets_usage_but_keeps_checkpoint(
        self,
        runner: ReviewTaskRunner,
    ) -> None:
        plan = self._plan(
            runner,
            SimpleNamespace(status=ReviewTaskStatus.PENDING, result=None),
        )

        assert plan.carry_result is None
        assert plan.clear_checkpoint is False
        assert plan.reset_usage is True


class TestRunLifecycle:
    async def test_completed_run_writes_tagged_result_and_full_progress(
        self,
        test_session: AsyncSession,
        test_user: User,
        runner: ReviewTaskRunner,
        fake_orchestrator: _FakeOrchestrator,
    ) -> None:
        thesis = await _create_thesis(test_session, test_user.id)
        fake_orchestrator.rules_total = 2
        fake_orchestrator.per_rule_issues = [[_make_issue("r1")], [_make_issue("r2")]]

        await runner.dispatch(thesis_id=thesis.id, user_id=test_user.id)
        await _wait_idle(runner)

        task = await ReviewTaskRepository(test_session).get_by_thesis_id(thesis.id)
        assert task is not None
        assert task.status == ReviewTaskStatus.COMPLETED
        assert task.result is not None
        assert {item["rule_type"] for item in task.result} == {"r1", "r2"}
        # Every issue carries the reviewer-mode source tag.
        assert all(item["source"] in ("agent", "agent_exp") for item in task.result)
        assert task.progress == {"rules_total": 2, "rules_completed": 2}
        runner._checkpoint_manager.delete_checkpoint.assert_awaited_with(task.id)  # type: ignore[attr-defined]  # noqa: SLF001

    async def test_stop_writes_partial_and_deletes_checkpoint(
        self,
        test_session: AsyncSession,
        test_user: User,
        runner: ReviewTaskRunner,
        fake_orchestrator: _FakeOrchestrator,
    ) -> None:
        thesis = await _create_thesis(test_session, test_user.id)
        fake_orchestrator.rules_total = 2
        fake_orchestrator.per_rule_issues = [[_make_issue("r1")]]
        fake_orchestrator.hang = True

        await runner.dispatch(thesis_id=thesis.id, user_id=test_user.id)
        await fake_orchestrator.entered.wait()
        result = await runner.request_cancel(thesis.id, "stop")

        assert result is not None
        assert result.status == ReviewTaskStatus.STOPPED
        assert result.result is not None
        assert [issue.rule_type for issue in result.result] == ["r1"]
        runner._checkpoint_manager.delete_checkpoint.assert_awaited()  # type: ignore[attr-defined]  # noqa: SLF001

    async def test_pause_keeps_checkpoint_for_resume(
        self,
        test_session: AsyncSession,
        test_user: User,
        runner: ReviewTaskRunner,
        fake_orchestrator: _FakeOrchestrator,
    ) -> None:
        thesis = await _create_thesis(test_session, test_user.id)
        fake_orchestrator.rules_total = 2
        fake_orchestrator.per_rule_issues = [[_make_issue("r1")]]
        fake_orchestrator.hang = True

        await runner.dispatch(thesis_id=thesis.id, user_id=test_user.id)
        await fake_orchestrator.entered.wait()
        result = await runner.request_cancel(thesis.id, "pause")

        assert result is not None
        assert result.status == ReviewTaskStatus.PAUSED
        runner._checkpoint_manager.delete_checkpoint.assert_not_awaited()  # type: ignore[attr-defined]  # noqa: SLF001

    async def test_cancel_without_task_row_returns_none(
        self,
        runner: ReviewTaskRunner,
    ) -> None:
        assert await runner.request_cancel(uuid4(), "stop") is None

    async def test_shutdown_pauses_inflight_runs(
        self,
        test_session: AsyncSession,
        test_user: User,
        runner: ReviewTaskRunner,
        fake_orchestrator: _FakeOrchestrator,
    ) -> None:
        thesis = await _create_thesis(test_session, test_user.id)
        fake_orchestrator.hang = True

        await runner.dispatch(thesis_id=thesis.id, user_id=test_user.id)
        await fake_orchestrator.entered.wait()
        await runner.shutdown()

        task = await ReviewTaskRepository(test_session).get_by_thesis_id(thesis.id)
        assert task is not None
        assert task.status == ReviewTaskStatus.PAUSED


class TestOrphanSettling:
    async def _seed_processing_row(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> DBThesis:
        thesis = await _create_thesis(session, user_id)
        repo = ReviewTaskRepository(session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.PROCESSING,
            ),
        )
        await session.commit()
        return thesis

    async def test_stop_settles_crash_victim_and_deletes_checkpoint(
        self,
        test_session: AsyncSession,
        test_user: User,
        runner: ReviewTaskRunner,
    ) -> None:
        thesis = await self._seed_processing_row(test_session, test_user.id)

        result = await runner.request_cancel(thesis.id, "stop")

        assert result is not None
        assert result.status == ReviewTaskStatus.STOPPED
        runner._checkpoint_manager.delete_checkpoint.assert_awaited()  # type: ignore[attr-defined]  # noqa: SLF001

    async def test_pause_settles_crash_victim_and_keeps_checkpoint(
        self,
        test_session: AsyncSession,
        test_user: User,
        runner: ReviewTaskRunner,
    ) -> None:
        thesis = await self._seed_processing_row(test_session, test_user.id)

        result = await runner.request_cancel(thesis.id, "pause")

        assert result is not None
        assert result.status == ReviewTaskStatus.PAUSED
        runner._checkpoint_manager.delete_checkpoint.assert_not_awaited()  # type: ignore[attr-defined]  # noqa: SLF001


class TestProgressAcrossResume:
    async def test_resume_clamps_progress_and_appends_new_issues(
        self,
        test_session: AsyncSession,
        test_user: User,
        runner: ReviewTaskRunner,
        fake_orchestrator: _FakeOrchestrator,
    ) -> None:
        """A resume can re-run a rule whose completion was already counted
        before the pause landed; the completed count must never exceed the
        total in any write."""
        thesis = await _create_thesis(test_session, test_user.id)
        repo = ReviewTaskRepository(test_session)
        await repo.create(data=ReviewTaskCreateData(thesis_id=thesis.id))
        await repo.update(
            data=ReviewTaskUpdateData(
                thesis_id=thesis.id,
                status=ReviewTaskStatus.PAUSED,
                result=[_make_issue("r1")],
                progress=ReviewProgress(rules_total=2, rules_completed=2),
            ),
        )
        await test_session.commit()

        fake_orchestrator.rules_total = 2
        fake_orchestrator.checkpoint_partial = [_make_issue("r1")]
        fake_orchestrator.per_rule_issues = [[_make_issue("r2")]]

        progress_writes: list[ReviewProgress] = []
        original_write = runner._write_status  # noqa: SLF001

        async def spying_write(thesis_id: UUID, status: Any, **kwargs: Any) -> None:
            progress = kwargs.get("progress")
            if isinstance(progress, ReviewProgress):
                progress_writes.append(progress)
            await original_write(thesis_id, status, **kwargs)

        runner._write_status = spying_write  # type: ignore[method-assign]  # noqa: SLF001

        await runner.dispatch(thesis_id=thesis.id, user_id=test_user.id)
        await _wait_idle(runner)

        assert progress_writes, "expected progress to be written during the run"
        assert all(p.rules_completed <= p.rules_total for p in progress_writes)

        task = await repo.get_by_thesis_id(thesis.id)
        assert task is not None
        assert task.status == ReviewTaskStatus.COMPLETED
        assert task.progress == {"rules_total": 2, "rules_completed": 2}
        assert {item["rule_type"] for item in task.result or []} == {"r1", "r2"}

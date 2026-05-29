from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

import structlog

from core.uow import UnitOfWork
from schemas import ThesisResponse
from schemas.review_task import (
    ReviewIssue,
    ReviewTaskCreateData,
    ReviewTaskResult,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)
from services.user_config_service import UserConfigService

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from uuid import UUID

    from agents.common.checkpoint_manager import CheckpointManager
    from agents.review.liang_adapted_baseline_reviewer import (
        LiangAdaptedBaselineReviewer,
    )
    from agents.review.pure_llm_reviewer import PureLLMReviewer
    from agents.review.review_orchestrator import ReviewOrchestrator
    from db.database import Database
    from models.review_task import ReviewTask

logger = structlog.get_logger()

CancelIntent = Literal["stop", "pause"]

_FRESH_START_STATUSES = frozenset(
    {
        ReviewTaskStatus.COMPLETED,
        ReviewTaskStatus.FAILED,
        ReviewTaskStatus.STOPPED,
    },
)


@dataclass
class _Inflight:
    task: asyncio.Task[None]
    intent: CancelIntent | None = None


@dataclass
class _DispatchPlan:
    preserved_pure: list[ReviewIssue]
    preserved_liang_adapted_baseline: list[ReviewIssue]
    carry_result: list[ReviewIssue] | None
    clear_checkpoint: bool


@dataclass
class _RunBuffers:
    agent_issues_so_far: list[ReviewIssue] = field(default_factory=list)


class ReviewTaskRunner:
    """Owns the review task lifecycle end-to-end.

    The runner is the single source of truth for everything that happens to a
    review task once dispatched: row-status transitions, fresh-vs-resume
    decisions, checkpoint cleanup, asyncio task creation and cancellation,
    partial-result preservation, and terminal DB writes.

    `ReviewService` only verifies ownership and delegates here, then formats
    DTOs for HTTP responses.
    """

    def __init__(
        self,
        database: Database,
        review_orchestrator: ReviewOrchestrator,
        pure_llm_reviewer: PureLLMReviewer,
        liang_adapted_baseline_reviewer: LiangAdaptedBaselineReviewer,
        checkpoint_manager: CheckpointManager,
    ) -> None:
        self._database = database
        self._review_orchestrator = review_orchestrator
        self._pure_llm_reviewer = pure_llm_reviewer
        self._liang_adapted_baseline_reviewer = liang_adapted_baseline_reviewer
        self._checkpoint_manager = checkpoint_manager
        self._inflight: dict[UUID, _Inflight] = {}

    async def dispatch(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        """No-op if a task is already PROCESSING for this thesis."""
        async with self._uow() as uow:
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)
            if task is None:
                task = await uow.review_tasks.create(
                    ReviewTaskCreateData(thesis_id=thesis_id),
                )

            if task.status == ReviewTaskStatus.PROCESSING:
                logger.warning(
                    "review_already_in_progress",
                    thesis_id=str(thesis_id),
                    user_id=str(user_id),
                )
                return

            plan = self._plan_dispatch(task)
            task_id = task.id

            await uow.review_tasks.update(
                ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=ReviewTaskStatus.PROCESSING,
                    result=plan.carry_result,
                    error_message=None,
                ),
            )

        if plan.clear_checkpoint:
            await self._checkpoint_manager.delete_checkpoint(task_id)

        asyncio_task: asyncio.Task[None] = asyncio.create_task(
            self._execute(
                task_id=task_id,
                thesis_id=thesis_id,
                user_id=user_id,
                preserved_pure=plan.preserved_pure,
                preserved_liang_adapted_baseline=plan.preserved_liang_adapted_baseline,
            ),
            name=f"review-runner:{task_id}",
        )

        self._inflight[task_id] = _Inflight(task=asyncio_task)
        asyncio_task.add_done_callback(
            lambda _t: self._inflight.pop(task_id, None),
        )

    async def request_cancel(
        self,
        thesis_id: UUID,
        intent: CancelIntent,
    ) -> ReviewTaskResult | None:
        """Idempotent when not PROCESSING. Settles orphan rows when PROCESSING
        has no live asyncio.Task (crash victim).
        """
        async with self._uow() as uow:
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)

        if task is None:
            return None

        if task.status == ReviewTaskStatus.PROCESSING and not await self._cancel(
            task.id,
            intent,
        ):
            await self._settle_orphan(task.id, thesis_id, intent)

        async with self._uow() as uow:
            updated = await uow.review_tasks.get_by_thesis_id(thesis_id)

        return ReviewTaskResult.model_validate(updated) if updated else None

    async def forget(self, thesis_id: UUID) -> bool:
        async with self._uow() as uow:
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)
            if task is None:
                return False
            task_id = task.id
            deleted = await uow.review_tasks.delete_by_thesis_id(thesis_id)

        if deleted:
            await self._checkpoint_manager.delete_checkpoint(task_id)

        return deleted

    async def shutdown(self) -> None:
        """Pause all in-flight reviews so they can resume after restart.

        Why: at process shutdown the checkpoint pool is about to close; cancelling
        in-flight tasks first (with pause intent) lets each finalize PAUSED + flush
        any finished pure_llm before the pool goes away. Rows that miss this
        window are caught by the startup sweep at next boot.
        """
        if not self._inflight:
            return

        snapshot = list(self._inflight.values())
        for entry in snapshot:
            entry.intent = "pause"
            entry.task.cancel()

        await asyncio.wait([entry.task for entry in snapshot])
        logger.info("review_runner_shutdown_completed", paused=len(snapshot))

    def _plan_dispatch(self, task: ReviewTask) -> _DispatchPlan:
        if task.status == ReviewTaskStatus.PAUSED:
            # Keep the paused partial visible in result until the streaming
            # callback overwrites it (no empty flash for UI).
            carry_result = (
                [ReviewIssue(**d) for d in task.result] if task.result else None
            )
            return _DispatchPlan(
                preserved_pure=self._extract_preserved_by_source(
                    task.result,
                    "pure_llm",
                ),
                preserved_liang_adapted_baseline=self._extract_preserved_by_source(
                    task.result,
                    "liang_adapted_baseline",
                ),
                carry_result=carry_result,
                clear_checkpoint=False,
            )
        # Fresh start: pending / completed / failed / stopped / new row.
        return _DispatchPlan(
            preserved_pure=[],
            preserved_liang_adapted_baseline=[],
            carry_result=None,
            clear_checkpoint=task.status in _FRESH_START_STATUSES,
        )

    async def _cancel(self, task_id: UUID, intent: CancelIntent) -> bool:
        entry = self._inflight.get(task_id)
        if entry is None:
            return False

        entry.intent = intent
        entry.task.cancel()
        await asyncio.wait({entry.task})
        return True

    async def _settle_orphan(
        self,
        task_id: UUID,
        thesis_id: UUID,
        intent: CancelIntent,
    ) -> None:
        terminal = (
            ReviewTaskStatus.STOPPED if intent == "stop" else ReviewTaskStatus.PAUSED
        )

        await self._write_status(thesis_id, terminal, result=None)

        if intent == "stop":
            await self._checkpoint_manager.delete_checkpoint(task_id)

        logger.info(
            "review_control_no_running_task",
            thesis_id=str(thesis_id),
            task_id=str(task_id),
            intent=intent,
        )

    async def _execute(
        self,
        task_id: UUID,
        thesis_id: UUID,
        user_id: UUID,
        preserved_pure: list[ReviewIssue],
        preserved_liang_adapted_baseline: list[ReviewIssue],
    ) -> None:
        try:
            await self._run(
                task_id=task_id,
                thesis_id=thesis_id,
                user_id=user_id,
                preserved_pure=preserved_pure,
                preserved_liang_adapted_baseline=preserved_liang_adapted_baseline,
            )
        except asyncio.CancelledError:
            logger.info(
                "review_cancelled_externally",
                thesis_id=str(thesis_id),
                task_id=str(task_id),
            )
            raise
        except Exception as e:
            logger.exception(
                "review_execution_failed",
                thesis_id=str(thesis_id),
                task_id=str(task_id),
                user_id=str(user_id),
                error=str(e),
            )
            await self._write_status(
                thesis_id,
                ReviewTaskStatus.FAILED,
                result=None,
                error_message=str(e),
            )

    async def _run(
        self,
        task_id: UUID,
        thesis_id: UUID,
        user_id: UUID,
        preserved_pure: list[ReviewIssue],
        preserved_liang_adapted_baseline: list[ReviewIssue],
    ) -> None:
        thesis, user_config = await self._load_thesis_and_user_config(
            thesis_id, user_id
        )
        buffers = _RunBuffers()

        agent_task, pure_task, liang_adapted_baseline_task = (
            self._launch_review_tasks(
                task_id=task_id,
                thesis=thesis,
                user_config=user_config,
                thesis_id=thesis_id,
                preserved_pure=preserved_pure,
                preserved_liang_adapted_baseline=preserved_liang_adapted_baseline,
                buffers=buffers,
            )
        )

        try:
            agent_issues = await agent_task
            pure_issues = await pure_task if pure_task is not None else preserved_pure
            liang_adapted_baseline_issues = (
                await liang_adapted_baseline_task
                if liang_adapted_baseline_task is not None
                else preserved_liang_adapted_baseline
            )
            merged = self._merge(
                agent_issues,
                pure_issues,
                liang_adapted_baseline_issues,
            )

            await self._write_status(
                thesis_id,
                ReviewTaskStatus.COMPLETED,
                result=merged,
            )
            await self._checkpoint_manager.delete_checkpoint(task_id)

            logger.info(
                "review_completed",
                thesis_id=str(thesis_id),
                task_id=str(task_id),
                issues_found=len(merged),
            )
        except asyncio.CancelledError:
            await self._handle_cancel(
                task_id=task_id,
                thesis_id=thesis_id,
                agent_task=agent_task,
                pure_task=pure_task,
                liang_adapted_baseline_task=liang_adapted_baseline_task,
                agent_issues_so_far=buffers.agent_issues_so_far,
                preserved_pure=preserved_pure,
                preserved_liang_adapted_baseline=preserved_liang_adapted_baseline,
            )

    async def _load_thesis_and_user_config(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> tuple[ThesisResponse, Any]:
        async with self._uow() as uow:
            db_thesis = await uow.theses.get_by_id(thesis_id)
            if db_thesis is None:
                msg = f"Thesis {thesis_id} not found"
                raise ValueError(msg)

            thesis = ThesisResponse.model_validate(db_thesis, from_attributes=True)
            user_config = await UserConfigService(uow).get_or_create_config(user_id)

        return thesis, user_config

    def _launch_review_tasks(  # noqa: PLR0913
        self,
        task_id: UUID,
        thesis: ThesisResponse,
        user_config: Any,
        thesis_id: UUID,
        preserved_pure: list[ReviewIssue],
        preserved_liang_adapted_baseline: list[ReviewIssue],
        buffers: _RunBuffers,
    ) -> tuple[
        asyncio.Task[list[ReviewIssue]],
        asyncio.Task[list[ReviewIssue]] | None,
        asyncio.Task[list[ReviewIssue]] | None,
    ]:
        async def on_partial(new_issues: list[ReviewIssue]) -> None:
            buffers.agent_issues_so_far.extend(new_issues)
            await self._write_status(
                thesis_id,
                ReviewTaskStatus.PROCESSING,
                result=self._merge(
                    buffers.agent_issues_so_far,
                    preserved_pure,
                    preserved_liang_adapted_baseline,
                ),
            )

        agent_task = asyncio.create_task(
            self._review_orchestrator.ainvoke(
                thesis=thesis,
                user_config=user_config,
                task_id=task_id,
                on_partial=on_partial,
            ),
            name=f"review-agent:{task_id}",
        )

        pure_task: asyncio.Task[list[ReviewIssue]] | None = (
            None
            if preserved_pure
            else asyncio.create_task(
                self._pure_llm_reviewer.ainvoke(
                    thesis=thesis,
                    user_config=user_config,
                ),
                name=f"review-pure:{task_id}",
            )
        )

        liang_adapted_baseline_task: asyncio.Task[list[ReviewIssue]] | None = (
            None
            if preserved_liang_adapted_baseline
            else asyncio.create_task(
                self._liang_adapted_baseline_reviewer.ainvoke(
                    thesis=thesis,
                    user_config=user_config,
                ),
                name=f"review-liang-adapted-baseline:{task_id}",
            )
        )

        return agent_task, pure_task, liang_adapted_baseline_task

    async def _handle_cancel(  # noqa: PLR0913
        self,
        task_id: UUID,
        thesis_id: UUID,
        agent_task: asyncio.Task[list[ReviewIssue]],
        pure_task: asyncio.Task[list[ReviewIssue]] | None,
        liang_adapted_baseline_task: asyncio.Task[list[ReviewIssue]] | None,
        agent_issues_so_far: list[ReviewIssue],
        preserved_pure: list[ReviewIssue],
        preserved_liang_adapted_baseline: list[ReviewIssue],
    ) -> None:
        finished_pure = _try_result(pure_task) or []
        finished_liang_adapted_baseline = (
            _try_result(liang_adapted_baseline_task) or []
        )

        for t in (agent_task, pure_task, liang_adapted_baseline_task):
            if t is not None and not t.done():
                t.cancel()

        await asyncio.gather(
            *(
                t
                for t in (agent_task, pure_task, liang_adapted_baseline_task)
                if t is not None
            ),
            return_exceptions=True,
        )

        entry = self._inflight.get(task_id)
        intent = entry.intent if entry else None
        if intent is None:
            raise asyncio.CancelledError

        if not agent_issues_so_far:
            agent_issues_so_far.extend(
                await self._review_orchestrator.get_partial_result(task_id),
            )

        merged = self._merge(
            agent_issues_so_far,
            finished_pure or preserved_pure,
            finished_liang_adapted_baseline or preserved_liang_adapted_baseline,
        )
        terminal = (
            ReviewTaskStatus.STOPPED if intent == "stop" else ReviewTaskStatus.PAUSED
        )
        # Stop always overwrites with the partial (possibly empty); pause keeps
        # the row's existing result if we found nothing new to report.
        result = merged if intent == "stop" or merged else None

        await self._write_status(thesis_id, terminal, result=result)
        if intent == "stop":
            await self._checkpoint_manager.delete_checkpoint(task_id)

        logger.info(
            "review_cancelled",
            thesis_id=str(thesis_id),
            task_id=str(task_id),
            intent=intent,
            partial_issues=len(merged),
        )

    def _merge(
        self,
        agent_issues: list[ReviewIssue],
        pure_issues: list[ReviewIssue],
        liang_adapted_baseline_issues: list[ReviewIssue],
    ) -> list[ReviewIssue]:
        return (
            [i.model_copy(update={"source": "agent"}) for i in agent_issues]
            + [i.model_copy(update={"source": "pure_llm"}) for i in pure_issues]
            + [
                i.model_copy(update={"source": "liang_adapted_baseline"})
                for i in liang_adapted_baseline_issues
            ]
        )

    def _extract_preserved_by_source(
        self,
        existing_result: list[dict[str, Any]] | None,
        source: str,
    ) -> list[ReviewIssue]:
        if not existing_result:
            return []
        return [
            issue
            for d in existing_result
            if (issue := ReviewIssue(**d)).source == source
        ]

    async def _write_status(
        self,
        thesis_id: UUID,
        status: ReviewTaskStatus,
        result: list[ReviewIssue] | None,
        error_message: str | None = None,
    ) -> None:
        async with self._uow() as uow:
            await uow.review_tasks.update(
                ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=status,
                    result=result,
                    error_message=error_message,
                ),
            )

    @asynccontextmanager
    async def _uow(self) -> AsyncIterator[UnitOfWork]:
        async with self._database.get_session() as session:
            yield UnitOfWork(session)


def _try_result(
    task: asyncio.Task[list[ReviewIssue]] | None,
) -> list[ReviewIssue] | None:
    if (
        task is None
        or not task.done()
        or task.cancelled()
        or task.exception() is not None
    ):
        return None

    return task.result()

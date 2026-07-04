from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from types import EllipsisType
from typing import TYPE_CHECKING, Any, Literal

import structlog
from langchain_core.callbacks import UsageMetadataCallbackHandler

from agents.providers.pricing import summarize_usage
from core.uow import UnitOfWork
from schemas import ReviewerMode, ThesisResponse
from schemas.review_task import (
    ReviewIssue,
    ReviewProgress,
    ReviewTaskCreateData,
    ReviewTaskResult,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
    ReviewUsage,
    merge_review_usage,
)
from services.user_config_service import UserConfigService

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from uuid import UUID

    from agents.common.checkpoint_manager import CheckpointManager
    from agents.review.review_orchestrator import ReviewOrchestrator
    from db.database import Database
    from models.review_task import ReviewTask
    from schemas.user.user_config import UserConfigResponse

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
    carry_result: list[ReviewIssue] | None
    clear_checkpoint: bool
    reset_usage: bool


@dataclass
class _RunBuffers:
    agent_issues_so_far: list[ReviewIssue] = field(default_factory=list)
    # None until the orchestrator reports how many rules will run.
    rules_total: int | None = None
    rules_completed: int = 0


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
        checkpoint_manager: CheckpointManager,
    ) -> None:
        self._database = database
        self._review_orchestrator = review_orchestrator
        self._checkpoint_manager = checkpoint_manager
        self._inflight: dict[UUID, _Inflight] = {}
        # Two concurrent dispatches could both read a non-PROCESSING row and
        # start duplicate runs on the same thread_id.
        self._dispatch_lock = asyncio.Lock()

    async def dispatch(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        """No-op if a task is already PROCESSING for this thesis."""
        async with self._dispatch_lock:
            await self._dispatch_locked(thesis_id=thesis_id, user_id=user_id)

    async def _dispatch_locked(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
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

            update_values: dict[str, Any] = {
                "thesis_id": thesis_id,
                "status": ReviewTaskStatus.PROCESSING,
                "result": plan.carry_result,
                "error_message": None,
            }
            if plan.reset_usage:
                update_values["usage"] = None
                update_values["progress"] = None
            await uow.review_tasks.update(ReviewTaskUpdateData(**update_values))

        if plan.clear_checkpoint:
            await self._checkpoint_manager.delete_checkpoint(task_id)

        asyncio_task: asyncio.Task[None] = asyncio.create_task(
            self._execute(
                task_id=task_id,
                thesis_id=thesis_id,
                user_id=user_id,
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
        in-flight tasks first (with pause intent) lets each finalize PAUSED before
        the pool goes away. Rows that miss this window are caught by the startup
        sweep at next boot.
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
            # Carry the paused partial so the UI never sees an empty result
            # while the resumed run streams updates over it. Usage stays:
            # the resumed run accumulates on top of it.
            carry_result = (
                [ReviewIssue(**d) for d in task.result] if task.result else None
            )
            return _DispatchPlan(
                carry_result=carry_result,
                clear_checkpoint=False,
                reset_usage=False,
            )
        # Fresh start: pending / completed / failed / stopped / new row.
        return _DispatchPlan(
            carry_result=None,
            clear_checkpoint=task.status in _FRESH_START_STATUSES,
            reset_usage=True,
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

        # `result` untouched: the crashed run may have persisted a partial.
        await self._write_status(thesis_id, terminal)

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
    ) -> None:
        try:
            await self._run(
                task_id=task_id,
                thesis_id=thesis_id,
                user_id=user_id,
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
                error_message=str(e),
            )

    async def _run(
        self,
        task_id: UUID,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        thesis, user_config = await self._load_thesis_and_user_config(
            thesis_id, user_id
        )
        buffers = _RunBuffers()
        # On resume, the stream only emits newly run rules; seeding with the
        # checkpoint's earlier issues keeps partial writes cumulative.
        buffers.agent_issues_so_far.extend(
            await self._review_orchestrator.get_partial_result(task_id),
        )
        source = _resolve_source(user_config)

        # Usage/progress baselines: a resumed run adds to what previous runs
        # consumed (dispatch cleared both columns on fresh starts).
        usage_baseline, progress_baseline = await self._read_baselines(thesis_id)
        if progress_baseline is not None:
            buffers.rules_total = progress_baseline.rules_total
            buffers.rules_completed = progress_baseline.rules_completed
        usage_handler = UsageMetadataCallbackHandler()
        provider_config = user_config.provider_config
        provider = provider_config.provider if provider_config else None

        def current_usage() -> ReviewUsage:
            return merge_review_usage(
                usage_baseline,
                summarize_usage(provider, usage_handler.usage_metadata),
            )

        def current_progress() -> ReviewProgress | EllipsisType:
            """`...` (leave the column untouched) until the total is known.

            Clamped: a resume can re-run a rule whose completion was already
            counted before the pause landed in the checkpoint.
            """
            if buffers.rules_total is None:
                return ...
            return ReviewProgress(
                rules_total=buffers.rules_total,
                rules_completed=min(buffers.rules_completed, buffers.rules_total),
            )

        async def on_rules_total(total: int) -> None:
            buffers.rules_total = total
            await self._write_status(
                thesis_id,
                ReviewTaskStatus.PROCESSING,
                progress=current_progress(),
            )

        async def on_partial(new_issues: list[ReviewIssue]) -> None:
            buffers.agent_issues_so_far.extend(new_issues)
            buffers.rules_completed += 1
            await self._write_status(
                thesis_id,
                ReviewTaskStatus.PROCESSING,
                result=_tag_source(buffers.agent_issues_so_far, source),
                usage=current_usage(),
                progress=current_progress(),
            )

        agent_task = asyncio.create_task(
            self._review_orchestrator.ainvoke(
                thesis=thesis,
                user_config=user_config,
                task_id=task_id,
                on_partial=on_partial,
                on_rules_total=on_rules_total,
                usage_callback=usage_handler,
            ),
            name=f"review-agent:{task_id}",
        )

        try:
            agent_issues = await agent_task
            tagged = _tag_source(agent_issues, source)
            usage = current_usage()

            # A pause between a rule finishing and its stream event being
            # consumed loses that increment; completion is the ground truth.
            if buffers.rules_total is not None:
                buffers.rules_completed = buffers.rules_total

            await self._write_status(
                thesis_id,
                ReviewTaskStatus.COMPLETED,
                result=tagged,
                usage=usage,
                progress=current_progress(),
            )
            await self._checkpoint_manager.delete_checkpoint(task_id)

            logger.info(
                "review_completed",
                thesis_id=str(thesis_id),
                task_id=str(task_id),
                issues_found=len(tagged),
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                cost_usd=usage.total_cost_usd,
            )
        except asyncio.CancelledError:
            await self._handle_cancel(
                task_id=task_id,
                thesis_id=thesis_id,
                agent_task=agent_task,
                agent_issues_so_far=buffers.agent_issues_so_far,
                source=source,
                usage=current_usage(),
                progress=current_progress(),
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

    async def _read_baselines(
        self,
        thesis_id: UUID,
    ) -> tuple[ReviewUsage | None, ReviewProgress | None]:
        async with self._uow() as uow:
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)
        if task is None:
            return None, None
        usage = ReviewUsage.model_validate(task.usage) if task.usage else None
        progress = (
            ReviewProgress.model_validate(task.progress) if task.progress else None
        )
        return usage, progress

    async def _handle_cancel(  # noqa: PLR0913
        self,
        task_id: UUID,
        thesis_id: UUID,
        agent_task: asyncio.Task[list[ReviewIssue]],
        agent_issues_so_far: list[ReviewIssue],
        source: str,
        usage: ReviewUsage,
        progress: ReviewProgress | EllipsisType,
    ) -> None:
        if not agent_task.done():
            agent_task.cancel()

        await asyncio.gather(agent_task, return_exceptions=True)

        entry = self._inflight.get(task_id)
        intent = entry.intent if entry else None
        if intent is None:
            raise asyncio.CancelledError

        if not agent_issues_so_far:
            agent_issues_so_far.extend(
                await self._review_orchestrator.get_partial_result(task_id),
            )

        partial = _tag_source(agent_issues_so_far, source)
        terminal = (
            ReviewTaskStatus.STOPPED if intent == "stop" else ReviewTaskStatus.PAUSED
        )
        result: list[ReviewIssue] | EllipsisType = (
            partial if intent == "stop" or partial else ...
        )

        await self._write_status(
            thesis_id,
            terminal,
            result=result,
            usage=usage,
            progress=progress,
        )
        if intent == "stop":
            await self._checkpoint_manager.delete_checkpoint(task_id)

        logger.info(
            "review_cancelled",
            thesis_id=str(thesis_id),
            task_id=str(task_id),
            intent=intent,
            partial_issues=len(partial),
        )

    async def _write_status(  # noqa: PLR0913
        self,
        thesis_id: UUID,
        status: ReviewTaskStatus,
        *,
        result: list[ReviewIssue] | None | EllipsisType = ...,
        error_message: str | None | EllipsisType = ...,
        usage: ReviewUsage | None | EllipsisType = ...,
        progress: ReviewProgress | None | EllipsisType = ...,
    ) -> None:
        """Update the row's status; `...` leaves a column untouched, None clears it."""
        values: dict[str, Any] = {"thesis_id": thesis_id, "status": status}
        if not isinstance(result, EllipsisType):
            values["result"] = result
        if not isinstance(error_message, EllipsisType):
            values["error_message"] = error_message
        if not isinstance(usage, EllipsisType):
            values["usage"] = usage
        if not isinstance(progress, EllipsisType):
            values["progress"] = progress

        async with self._uow() as uow:
            await uow.review_tasks.update(ReviewTaskUpdateData(**values))

    @asynccontextmanager
    async def _uow(self) -> AsyncIterator[UnitOfWork]:
        async with self._database.get_session() as session:
            yield UnitOfWork(session)


def _resolve_source(user_config: UserConfigResponse) -> str:
    return (
        "agent_exp" if user_config.reviewer_mode == ReviewerMode.EXP else "agent"
    )


def _tag_source(issues: list[ReviewIssue], source: str) -> list[ReviewIssue]:
    return [i.model_copy(update={"source": source}) for i in issues]

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any, Literal

import structlog

from agents.common.agent_utils import build_workflow_config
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
    from collections.abc import Iterator
    from uuid import UUID

    from agents.common.checkpoint_manager import CheckpointManager
    from agents.review.pure_llm_reviewer import PureLLMReviewer
    from agents.review.review_orchestrator import ReviewOrchestrator
    from db.database import Database

logger = structlog.get_logger()

CancelIntent = Literal["stop", "pause"]
_PENDING_WRITE_FIELDS = 3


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
        checkpoint_manager: CheckpointManager,
    ) -> None:
        self._database = database
        self._review_orchestrator = review_orchestrator
        self._pure_llm_reviewer = pure_llm_reviewer
        self._checkpoint_manager = checkpoint_manager
        self._running_tasks: dict[UUID, asyncio.Task[None]] = {}
        self._cancel_intent: dict[UUID, CancelIntent] = {}

    async def dispatch(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        """Trigger a review: pick fresh-vs-resume, prepare the row, launch the task.

        Idempotent on PROCESSING: if a task is already running for this thesis,
        the call returns without launching another.
        """
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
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

            preserved_pure = self._extract_preserved_pure_llm(task.result)
            fresh = task.status in (
                ReviewTaskStatus.COMPLETED,
                ReviewTaskStatus.FAILED,
                ReviewTaskStatus.STOPPED,
            )
            resuming = task.status == ReviewTaskStatus.PAUSED
            task_id = task.id

            # On resume, keep the paused partial visible in result until the
            # streaming callback overwrites it (no empty flash for UI).
            carry_result = (
                [ReviewIssue(**d) for d in task.result]
                if resuming and task.result
                else None
            )
            await uow.review_tasks.update(
                ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=ReviewTaskStatus.PROCESSING,
                    result=carry_result,
                    error_message=None,
                ),
            )

        if fresh:
            await self._checkpoint_manager.delete_checkpoint(task_id)
            preserved_pure = []

        asyncio_task: asyncio.Task[None] = asyncio.create_task(
            self._execute(
                task_id=task_id,
                thesis_id=thesis_id,
                user_id=user_id,
                preserved_pure=preserved_pure,
            ),
            name=f"review-runner:{task_id}",
        )
        self._running_tasks[task_id] = asyncio_task
        asyncio_task.add_done_callback(
            lambda _t: self._running_tasks.pop(task_id, None),
        )

    async def request_cancel(
        self,
        thesis_id: UUID,
        intent: CancelIntent,
    ) -> ReviewTaskResult | None:
        """Stop or pause a review. Returns the updated row, or None if absent.

        If the row is not PROCESSING, returns it unchanged (idempotent).
        If PROCESSING but no asyncio.Task is registered (crash-victim row), the
        runner settles the row directly.
        """
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)

        if task is None:
            return None

        if task.status != ReviewTaskStatus.PROCESSING:
            return ReviewTaskResult.model_validate(task)

        task_id = task.id
        cancelled = await self._cancel(task_id, intent)

        if not cancelled:
            terminal = (
                ReviewTaskStatus.STOPPED
                if intent == "stop"
                else ReviewTaskStatus.PAUSED
            )
            await self._finalize(thesis_id, terminal, result=None)
            if intent == "stop":
                await self._checkpoint_manager.delete_checkpoint(task_id)
            logger.info(
                "review_control_no_running_task",
                thesis_id=str(thesis_id),
                task_id=str(task_id),
                intent=intent,
            )

        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            updated = await uow.review_tasks.get_by_thesis_id(thesis_id)

        return ReviewTaskResult.model_validate(updated) if updated else None

    async def forget(self, thesis_id: UUID) -> bool:
        """Delete the row and drop its checkpoint thread. Returns False if absent."""
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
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
        if not self._running_tasks:
            return
        snapshot = list(self._running_tasks.items())
        for task_id, _ in snapshot:
            self._cancel_intent[task_id] = "pause"
        for _, t in snapshot:
            t.cancel()
        await asyncio.wait([t for _, t in snapshot])
        logger.info("review_runner_shutdown_completed", paused=len(snapshot))

    async def _cancel(self, task_id: UUID, intent: CancelIntent) -> bool:
        task = self._running_tasks.get(task_id)
        if task is None:
            return False
        self._cancel_intent[task_id] = intent
        task.cancel()
        await asyncio.wait({task})
        return True

    async def _execute(
        self,
        task_id: UUID,
        thesis_id: UUID,
        user_id: UUID,
        preserved_pure: list[ReviewIssue],
    ) -> None:
        try:
            await self._run(
                task_id=task_id,
                thesis_id=thesis_id,
                user_id=user_id,
                preserved_pure=preserved_pure,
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
            await self._finalize(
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
    ) -> None:
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            db_thesis = await uow.theses.get_by_id(thesis_id)
            if db_thesis is None:
                msg = f"Thesis {thesis_id} not found"
                raise ValueError(msg)
            thesis = ThesisResponse.model_validate(db_thesis, from_attributes=True)
            user_config = await UserConfigService(uow).get_or_create_config(user_id)

        agent_issues_so_far: list[ReviewIssue] = []

        async def on_partial(new_issues: list[ReviewIssue]) -> None:
            agent_issues_so_far.extend(new_issues)
            await self._finalize(
                thesis_id,
                ReviewTaskStatus.PROCESSING,
                result=self._merge(agent_issues_so_far, preserved_pure),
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

        try:
            agent_issues = await agent_task
            pure_issues = await pure_task if pure_task is not None else preserved_pure
            merged = self._merge(agent_issues, pure_issues)

            await self._finalize(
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
                agent_issues_so_far=agent_issues_so_far,
                preserved_pure=preserved_pure,
            )

    async def _handle_cancel(  # noqa: PLR0913
        self,
        task_id: UUID,
        thesis_id: UUID,
        agent_task: asyncio.Task[list[ReviewIssue]],
        pure_task: asyncio.Task[list[ReviewIssue]] | None,
        agent_issues_so_far: list[ReviewIssue],
        preserved_pure: list[ReviewIssue],
    ) -> None:
        finished_pure: list[ReviewIssue] = []
        if (
            pure_task is not None
            and pure_task.done()
            and not pure_task.cancelled()
            and pure_task.exception() is None
        ):
            finished_pure = pure_task.result()

        for t in (agent_task, pure_task):
            if t is not None and not t.done():
                t.cancel()
        await asyncio.gather(
            *(t for t in (agent_task, pure_task) if t is not None),
            return_exceptions=True,
        )

        intent = self._cancel_intent.pop(task_id, None)
        if intent is None:
            raise asyncio.CancelledError

        if not agent_issues_so_far:
            agent_issues_so_far.extend(await self._read_agent_partial(task_id))
        merged = self._merge(agent_issues_so_far, finished_pure or preserved_pure)

        terminal = (
            ReviewTaskStatus.STOPPED if intent == "stop" else ReviewTaskStatus.PAUSED
        )
        # Stop always overwrites with the partial (possibly empty); pause keeps
        # the row's existing result if we found nothing new to report.
        result = merged if intent == "stop" or merged else None
        await self._finalize(thesis_id, terminal, result=result)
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
    ) -> list[ReviewIssue]:
        return [i.model_copy(update={"source": "agent"}) for i in agent_issues] + [
            i.model_copy(update={"source": "pure_llm"}) for i in pure_issues
        ]

    def _extract_preserved_pure_llm(
        self,
        existing_result: list[dict[str, Any]] | list[ReviewIssue] | None,
    ) -> list[ReviewIssue]:
        if not existing_result:
            return []
        preserved: list[ReviewIssue] = []
        for item in existing_result:
            issue = item if isinstance(item, ReviewIssue) else ReviewIssue(**item)
            if issue.source == "pure_llm":
                preserved.append(issue)
        return preserved

    async def _read_agent_partial(self, task_id: UUID) -> list[ReviewIssue]:
        try:
            checkpointer = self._checkpoint_manager.get_checkpointer()
            tup = await checkpointer.aget_tuple(build_workflow_config(task_id))
        except Exception as e:
            logger.warning(
                "read_agent_partial_failed",
                task_id=str(task_id),
                error=str(e),
            )
            return []
        if tup is None:
            return []

        out: list[ReviewIssue] = []
        for item in self._iter_checkpoint_result_items(tup):
            if isinstance(item, ReviewIssue):
                out.append(item)
            elif isinstance(item, dict):
                out.append(ReviewIssue(**item))
        return out

    def _iter_checkpoint_result_items(self, tup: Any) -> Iterator[Any]:
        # Applied channel values (from completed supersteps).
        channel_values = tup.checkpoint.get("channel_values", {})
        applied = channel_values.get("result", [])
        if isinstance(applied, list):
            yield from applied

        # Pending writes (from nodes that completed within an in-flight superstep —
        # e.g. parallel check_rule fan-out where some rules finished before
        # stop/pause arrived). Each entry is shaped (task_id, channel, value).
        for write in tup.pending_writes or []:
            if len(write) < _PENDING_WRITE_FIELDS:
                continue
            channel, value = write[1], write[2]
            if channel != "result":
                continue
            if isinstance(value, list):
                yield from value
            else:
                yield value

    async def _finalize(
        self,
        thesis_id: UUID,
        status: ReviewTaskStatus,
        result: list[ReviewIssue] | None,
        error_message: str | None = None,
    ) -> None:
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            await uow.review_tasks.update(
                ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=status,
                    result=result,
                    error_message=error_message,
                ),
            )

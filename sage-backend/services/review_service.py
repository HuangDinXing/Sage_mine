import asyncio
from collections.abc import Iterator
from typing import Any, Literal
from uuid import UUID

import structlog

from agents.common.checkpoint_manager import CheckpointManager
from agents.review.pure_llm_reviewer import PureLLMReviewer
from agents.review.review_orchestrator import ReviewOrchestrator
from core.uow import UnitOfWork
from db.database import Database
from schemas import ThesisResponse
from schemas.review_task import (
    ReviewIssue,
    ReviewTaskCreateData,
    ReviewTaskResult,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)
from services.user_config_service import UserConfigService
from utils import Config

logger = structlog.get_logger()


_CancelIntent = Literal["stop", "pause"]
_PENDING_WRITE_FIELDS = 3


class ReviewService:
    def __init__(
        self,
        database: Database,
        review_orchestrator: ReviewOrchestrator,
        pure_llm_reviewer: PureLLMReviewer,
        checkpoint_manager: CheckpointManager,
        config: Config,
    ):
        self._database = database
        self._review_orchestrator = review_orchestrator
        self._pure_llm_reviewer = pure_llm_reviewer
        self._checkpoint_manager = checkpoint_manager
        self._config = config
        self._running_tasks: dict[UUID, asyncio.Task[None]] = {}
        self._cancel_intent: dict[UUID, _CancelIntent] = {}

    async def trigger_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        try:
            await self._verify_thesis_ownership(thesis_id, user_id)

            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                task = await uow.review_tasks.get_by_thesis_id(thesis_id)

                if task is None:
                    create_data = ReviewTaskCreateData(thesis_id=thesis_id)
                    task = await uow.review_tasks.create(create_data)

                if task.status == ReviewTaskStatus.PROCESSING:
                    logger.warning(
                        "review_already_in_progress",
                        thesis_id=str(thesis_id),
                        user_id=str(user_id),
                    )
                    return

                preserved_pure = self._extract_preserved_pure_llm(task.result)
                fresh = task.status in (
                    ReviewTaskStatus.COMPLETED.value,
                    ReviewTaskStatus.FAILED.value,
                    ReviewTaskStatus.STOPPED.value,
                )
                resuming = task.status == ReviewTaskStatus.PAUSED.value

                task_id = task.id

                # On resume, keep the paused partial visible in result until
                # the streaming callback overwrites it (no empty flash for UI).
                carry_result = (
                    [ReviewIssue(**d) for d in task.result]
                    if resuming and task.result
                    else None
                )
                update_data = ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=ReviewTaskStatus.PROCESSING,
                    result=carry_result,
                    error_message=None,
                )
                await uow.review_tasks.update(update_data)

            if fresh:
                await self._checkpoint_manager.delete_checkpoint(task_id)
                preserved_pure = []

            await self._run_review(
                task_id=task_id,
                thesis_id=thesis_id,
                user_id=user_id,
                preserved_pure=preserved_pure,
            )
        except Exception as e:
            logger.exception(
                "trigger_review_failed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
                error=str(e),
            )
            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                update_data = ReviewTaskUpdateData(
                    thesis_id=thesis_id,
                    status=ReviewTaskStatus.FAILED,
                    error_message=str(e),
                )
                await uow.review_tasks.update(update_data)

    async def shutdown(self) -> None:
        """Pause all in-flight reviews so they can resume after restart.

        Why: at shutdown the checkpoint pool is about to close; cancelling
        in-flight tasks first (with pause intent) lets each finalize PAUSED
        + flush any finished pure_llm before the pool goes away. Rows that
        miss this window are caught by _mark_in_flight_as_paused at next startup.

        How to apply: invoked by LifecycleManager.shutdown before pool cleanup.
        """
        if not self._running_tasks:
            return
        snapshot = list(self._running_tasks.items())
        for task_id, _ in snapshot:
            self._cancel_intent[task_id] = "pause"
        for _, t in snapshot:
            t.cancel()
        await asyncio.wait([t for _, t in snapshot])
        logger.info("review_service_shutdown_completed", paused=len(snapshot))

    async def stop_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ReviewTaskResult | None:
        return await self._control(thesis_id, user_id, intent="stop")

    async def pause_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ReviewTaskResult | None:
        return await self._control(thesis_id, user_id, intent="pause")

    async def get_review(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ReviewTaskResult | None:
        thesis_exists = await self._thesis_belongs_to_user(thesis_id, user_id)
        if not thesis_exists:
            return None

        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)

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
            uow = UnitOfWork(session)
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)
            if task is None:
                return False
            task_id = task.id
            deleted = await uow.review_tasks.delete_by_thesis_id(thesis_id)

        if deleted:
            await self._checkpoint_manager.delete_checkpoint(task_id)

        return deleted

    async def _control(
        self,
        thesis_id: UUID,
        user_id: UUID,
        intent: _CancelIntent,
    ) -> ReviewTaskResult | None:
        thesis_exists = await self._thesis_belongs_to_user(thesis_id, user_id)
        if not thesis_exists:
            return None

        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            task = await uow.review_tasks.get_by_thesis_id(thesis_id)

        if task is None:
            return None

        if task.status != ReviewTaskStatus.PROCESSING.value:
            return ReviewTaskResult.model_validate(task)

        task_id = task.id
        running = self._running_tasks.get(task_id)

        if running is None:
            terminal_status = (
                ReviewTaskStatus.STOPPED
                if intent == "stop"
                else ReviewTaskStatus.PAUSED
            )
            await self._finalize(thesis_id, terminal_status, result=None)
            if intent == "stop":
                await self._checkpoint_manager.delete_checkpoint(task_id)
            logger.info(
                "review_control_no_running_task",
                thesis_id=str(thesis_id),
                task_id=str(task_id),
                intent=intent,
            )
        else:
            self._cancel_intent[task_id] = intent
            running.cancel()
            await asyncio.wait({running})

        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            updated = await uow.review_tasks.get_by_thesis_id(thesis_id)

        return ReviewTaskResult.model_validate(updated) if updated else None

    async def _verify_thesis_ownership(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        async with self._database.get_session() as session:
            uow = UnitOfWork(session)
            if not await uow.theses.exists_by_id_and_user(thesis_id, user_id):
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
            uow = UnitOfWork(session)
            return await uow.theses.exists_by_id_and_user(thesis_id, user_id)

    async def _run_review(
        self,
        task_id: UUID,
        thesis_id: UUID,
        user_id: UUID,
        preserved_pure: list[ReviewIssue],
    ) -> None:
        try:
            await self._execute_review(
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

    async def _execute_review(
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

            thesis = ThesisResponse.model_validate(
                db_thesis,
                from_attributes=True,
            )

            user_config_service = UserConfigService(uow)
            user_config = await user_config_service.get_or_create_config(user_id)

        self._running_tasks[task_id] = asyncio.current_task()  # type: ignore[assignment]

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
        finally:
            self._running_tasks.pop(task_id, None)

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
        kept_pure = finished_pure or preserved_pure

        if intent == "stop":
            # Trust the streaming accumulator first; fall back to checkpoint
            # in case a rule completed but its callback didn't fire in time.
            if not agent_issues_so_far:
                agent_issues_so_far.extend(await self._read_agent_partial(task_id))
            merged = self._merge(agent_issues_so_far, kept_pure)
            await self._finalize(thesis_id, ReviewTaskStatus.STOPPED, result=merged)
            await self._checkpoint_manager.delete_checkpoint(task_id)
            logger.info(
                "review_stopped",
                thesis_id=str(thesis_id),
                task_id=str(task_id),
                partial_issues=len(merged),
            )
        elif intent == "pause":
            # Same partial-collection path as stop: surface every rule
            # that finished so the frontend can render progress while paused.
            if not agent_issues_so_far:
                agent_issues_so_far.extend(await self._read_agent_partial(task_id))
            merged = self._merge(agent_issues_so_far, kept_pure)
            await self._finalize(
                thesis_id,
                ReviewTaskStatus.PAUSED,
                result=merged if merged else None,
            )
            logger.info(
                "review_paused",
                thesis_id=str(thesis_id),
                task_id=str(task_id),
                partial_issues=len(merged),
                preserved_pure=len(kept_pure),
            )
        else:
            raise asyncio.CancelledError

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
            tup = await checkpointer.aget_tuple(
                {"configurable": {"thread_id": str(task_id)}},
            )
        except Exception as e:
            logger.warning(
                "read_agent_partial_failed",
                task_id=str(task_id),
                error=str(e),
            )
            return []
        if tup is None:
            return []

        raw_items: list[Any] = list(self._iter_checkpoint_result_items(tup))
        out: list[ReviewIssue] = []
        for item in raw_items:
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

        # Pending writes (from nodes that completed within an in-flight
        # superstep — e.g. parallel check_rule fan-out where some rules
        # finished before stop/pause arrived). Each entry is shaped
        # (task_id, channel, value).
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

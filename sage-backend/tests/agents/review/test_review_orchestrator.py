"""Tests for the review orchestrator's node-level error handling and state channel."""

import asyncio
import datetime
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.store.memory import InMemoryStore

from agents.common.context import AgentContext
from agents.review.review_orchestrator import ReviewOrchestrator, _extend_result
from schemas import Language, ReviewerMode, Rule
from schemas.review_task import ReviewIssue
from schemas.user.user_config import ConversionMode, UserConfigResponse

_RULE_ANALYSIS_TIMEOUT = 600


def _make_issue(rule_type: str = "rule-a") -> ReviewIssue:
    return ReviewIssue(
        rule_type=rule_type,
        location="section 1",
        explanation="violating text",
        suggestion="fix it",
    )


def _make_user_config(custom_rules: list[Rule] | None = None) -> UserConfigResponse:
    now = datetime.datetime.now(datetime.UTC)
    return UserConfigResponse(
        id=uuid4(),
        user_id=uuid4(),
        language=Language.ZH_TW,
        custom_rules=custom_rules,
        provider_config=None,
        conversion_mode=ConversionMode.MINERU_PIPELINE,
        reviewer_mode=ReviewerMode.EXP,
        created_at=now,
        updated_at=now,
    )


def _make_context(custom_rules: list[Rule] | None = None) -> AgentContext:
    return AgentContext(
        thesis_id=uuid4(),
        user_config=_make_user_config(custom_rules),
    )


def _make_orchestrator(
    reviewer: Any = None,
    timeout: float = _RULE_ANALYSIS_TIMEOUT,
) -> ReviewOrchestrator:
    checkpoint_manager = MagicMock()
    checkpoint_manager.get_checkpointer.return_value = MemorySaver()
    return ReviewOrchestrator(
        reviewer=reviewer or MagicMock(),
        store=InMemoryStore(),
        checkpoint_manager=checkpoint_manager,
        config=SimpleNamespace(  # type: ignore[arg-type]
            rule_analysis_timeout=timeout,
            review_max_concurrency=8,
        ),
    )


async def _check_rule(
    orchestrator: ReviewOrchestrator,
    rule: Rule,
) -> dict[str, list[ReviewIssue]]:
    node = orchestrator._ReviewOrchestrator__check_rule  # type: ignore[attr-defined]  # noqa: SLF001
    update = await node({"rule": rule, "context": _make_context()})
    return cast("dict[str, list[ReviewIssue]]", update)


class TestExtendResult:
    def test_appends_updates_in_order(self) -> None:
        first = _make_issue("rule-a")
        second = _make_issue("rule-b")

        merged = _extend_result([], [[first], [second]])

        assert merged == [first, second]

    def test_batching_invariant(self) -> None:
        state = [_make_issue("seed")]
        batch_a = [_make_issue("rule-a")]
        batch_b = [_make_issue("rule-b")]

        split = _extend_result(_extend_result(state, [batch_a]), [batch_b])
        combined = _extend_result(state, [batch_a, batch_b])

        assert split == combined

    def test_does_not_mutate_current(self) -> None:
        state: list[ReviewIssue] = []

        _extend_result(state, [[_make_issue()]])

        assert state == []


class TestCheckRuleDegradation:
    async def test_timeout_becomes_timeout_issue(self) -> None:
        async def hang(**_: Any) -> list[ReviewIssue]:
            await asyncio.sleep(30)
            return []

        reviewer = MagicMock()
        reviewer.ainvoke = AsyncMock(side_effect=hang)
        rule = Rule(name="rule-a", description="desc")

        update = await _check_rule(_make_orchestrator(reviewer, timeout=0.05), rule)

        issues = update["result"]
        assert len(issues) == 1
        assert issues[0].rule_type == "rule-a"

    async def test_generic_error_becomes_error_issue(self) -> None:
        reviewer = MagicMock()
        reviewer.ainvoke = AsyncMock(side_effect=RuntimeError("boom"))
        rule = Rule(name="rule-b", description="desc")

        update = await _check_rule(_make_orchestrator(reviewer), rule)

        issues = update["result"]
        assert len(issues) == 1
        assert issues[0].rule_type == "rule-b"

    async def test_cancellation_propagates(self) -> None:
        started = asyncio.Event()

        async def hang(**_: Any) -> list[ReviewIssue]:
            started.set()
            await asyncio.sleep(30)
            return []

        reviewer = MagicMock()
        reviewer.ainvoke = AsyncMock(side_effect=hang)
        rule = Rule(name="rule-c", description="desc")

        task = asyncio.create_task(_check_rule(_make_orchestrator(reviewer), rule))
        await started.wait()
        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task


class TestWorkflowErrorDegradation:
    async def test_failed_rule_degrades_while_others_complete(self) -> None:
        ok_rule = Rule(name="ok-rule", description="desc")
        bad_rule = Rule(name="bad-rule", description="desc")

        async def fake_ainvoke(rule: Rule, **_: Any) -> list[ReviewIssue]:
            if rule.name == "bad-rule":
                msg = "boom"
                raise RuntimeError(msg)
            return [_make_issue(rule.name)]

        reviewer = MagicMock()
        reviewer.ainvoke = AsyncMock(side_effect=fake_ainvoke)
        orchestrator = _make_orchestrator(reviewer)

        workflow = orchestrator._ReviewOrchestrator__workflow  # type: ignore[attr-defined]  # noqa: SLF001
        context = _make_context(custom_rules=[ok_rule, bad_rule])
        task_id = uuid4()

        final = await workflow.ainvoke(
            {"rules": [], "result": []},
            context=context,
            config={"configurable": {"thread_id": str(task_id)}},
        )

        issues = final["result"]
        assert {i.rule_type for i in issues} == {"ok-rule", "bad-rule"}
        ok_issues = [i for i in issues if i.rule_type == "ok-rule"]
        assert ok_issues[0].explanation == "violating text"

        # The pause/resume path reads the same channel through aget_state;
        # the DeltaChannel replay must reconstruct the accumulated list.
        partial = await orchestrator.get_partial_result(task_id)
        assert {i.rule_type for i in partial} == {"ok-rule", "bad-rule"}


class TestResumeAfterCancel:
    async def test_resume_only_reruns_unfinished_rules(self) -> None:
        fast_rule = Rule(name="fast-rule", description="desc")
        slow_rule = Rule(name="slow-rule", description="desc")
        calls: list[str] = []
        first_run = True

        async def fake_ainvoke(rule: Rule, **_: Any) -> list[ReviewIssue]:
            calls.append(rule.name)
            if rule.name == "slow-rule" and first_run:
                await asyncio.sleep(30)
            return [_make_issue(rule.name)]

        reviewer = MagicMock()
        reviewer.ainvoke = AsyncMock(side_effect=fake_ainvoke)
        orchestrator = _make_orchestrator(reviewer)
        workflow = orchestrator._ReviewOrchestrator__workflow  # type: ignore[attr-defined]  # noqa: SLF001
        context = _make_context(custom_rules=[fast_rule, slow_rule])
        task_id = uuid4()
        config = {"configurable": {"thread_id": str(task_id)}}

        run = asyncio.create_task(
            workflow.ainvoke({"rules": [], "result": []}, context=context, config=config),
        )

        # Wait until the fast rule's write is committed, mirroring a pause
        # that lands while the slow rule is still mid-flight.
        async with asyncio.timeout(10):
            while not await orchestrator.get_partial_result(task_id):
                await asyncio.sleep(0.05)

        run.cancel()
        with pytest.raises(asyncio.CancelledError):
            await run

        partial = await orchestrator.get_partial_result(task_id)
        assert {i.rule_type for i in partial} == {"fast-rule"}

        first_run = False
        final = await workflow.ainvoke(None, context=context, config=config)

        assert {i.rule_type for i in final["result"]} == {"fast-rule", "slow-rule"}
        # fast-rule's committed write is reused; slow-rule ran on both attempts.
        assert sorted(calls) == ["fast-rule", "slow-rule", "slow-rule"]

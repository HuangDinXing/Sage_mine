import asyncio
from collections.abc import Awaitable, Callable, Sequence
from typing import Annotated, Any, TypedDict
from uuid import UUID

import structlog
from langchain_core.callbacks import UsageMetadataCallbackHandler
from langgraph.channels.delta import DeltaChannel
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.types import Send

from agents.common.checkpoint_manager import CheckpointManager
from agents.common.context import AgentContext
from agents.common.thesis_store import thesis_scope
from agents.review.error_handling import create_error_response, create_timeout_response
from agents.review.exceptions import RuleConversionError
from agents.review.reviewer import Reviewer
from agents.review.rule_parser import parse_rules
from schemas import Rule
from schemas.review_task import ReviewIssue
from schemas.thesis.thesis import ThesisResponse
from schemas.user.user_config import UserConfigResponse
from utils import Config

OnPartialFn = Callable[[list[ReviewIssue]], Awaitable[None]]
OnRulesTotalFn = Callable[[int], Awaitable[None]]

logger = structlog.get_logger()


def _extend_result(
    current: list[ReviewIssue],
    updates: Sequence[list[ReviewIssue]],
) -> list[ReviewIssue]:
    """DeltaChannel reducer: deterministic and batching-invariant."""
    merged = list(current)
    for update in updates:
        merged.extend(update)
    return merged


class ReviewState(TypedDict):
    rules: list[Rule]
    result: Annotated[list[ReviewIssue], DeltaChannel(_extend_result)]


class CheckRulePayload(TypedDict):
    rule: Rule
    context: AgentContext


class ReviewOrchestrator:
    def __init__(
        self,
        reviewer: Reviewer,
        store: BaseStore,
        checkpoint_manager: CheckpointManager,
        config: Config,
    ) -> None:
        self.__reviewer = reviewer
        self.__store = store
        self.__checkpoint_manager = checkpoint_manager
        self.__config = config
        self.__workflow = self.__create_workflow()

    def __create_workflow(
        self,
    ) -> CompiledStateGraph[
        ReviewState,
        AgentContext,
        ReviewState,
        ReviewState,
    ]:
        workflow_builder = StateGraph(
            ReviewState,
            context_schema=AgentContext,
        )

        workflow_builder.add_node("transform_rules", self.__transform_rules)  # type: ignore[arg-type]
        workflow_builder.add_node("check_rule", self.__check_rule)

        workflow_builder.add_edge(START, "transform_rules")

        workflow_builder.add_conditional_edges(
            "transform_rules",
            self.__map_rules,
        )

        workflow_builder.add_edge("check_rule", END)

        return workflow_builder.compile(  # type: ignore[return-value]
            store=self.__store,
            checkpointer=self.__checkpoint_manager.get_checkpointer(),
        )

    def __transform_rules(
        self,
        _: ReviewState,
        runtime: Runtime[AgentContext],
    ) -> ReviewState:
        custom = runtime.context.user_config.custom_rules

        try:
            rules = custom if custom else parse_rules()
            logger.debug(
                "rules_parsed",
                rules_count=len(rules),
                custom_rules_used=bool(custom),
                user_id=str(runtime.context.user_config.user_id),
            )
        except Exception as exc:
            logger.exception(
                "rule_conversion_failed",
                user_id=str(runtime.context.user_config.user_id),
                error=str(exc),
            )
            msg = "Unable to convert rules"
            raise RuleConversionError(msg) from exc

        return {
            "rules": rules,
            "result": [],
        }

    def __map_rules(
        self,
        state: ReviewState,
        runtime: Runtime[AgentContext],
    ) -> list[Send]:
        rules = state.get("rules", [])

        return [
            Send(
                "check_rule",
                {
                    "rule": rule,
                    "context": runtime.context,
                },
            )
            for rule in rules
        ]

    async def __check_rule(
        self,
        state: CheckRulePayload,
    ) -> dict[str, list[ReviewIssue]]:
        """Run one rule analysis, degrading timeouts and failures to error issues.

        The degradation lives in the node (not a langgraph `error_handler`)
        because as of langgraph 1.2.7 an error handler on a `Send` target runs
        but does not suppress the original exception at loop exit, failing the
        whole review. Cancellation propagates — a paused or stopped run must
        not fabricate error issues.
        """
        rule = state["rule"]
        context = state["context"]
        language = context.user_config.language
        user_id = context.user_config.user_id
        thesis_id = context.thesis_id

        try:
            async with asyncio.timeout(self.__config.rule_analysis_timeout):
                result = await self.__reviewer.ainvoke(rule=rule, context=context)
        except TimeoutError:
            issues = create_timeout_response(
                rule,
                language,
                self.__config.rule_analysis_timeout,
                user_id,
                thesis_id,
            )
            return {"result": issues}
        except Exception as e:
            issues = create_error_response(rule, e, language, user_id, thesis_id)
            return {"result": issues}

        return {"result": result}

    async def get_partial_result(self, task_id: UUID) -> list[ReviewIssue]:
        """Read accumulated `result` issues for a thread, folding pending writes.

        `aget_state` runs `apply_writes` over `pending_writes`, so this returns
        the same partial list whether the fan-out superstep is mid-flight or
        already committed. Returns [] on read failure so cancel paths stay safe.
        """
        thread_config = {"configurable": {"thread_id": str(task_id)}}
        try:
            snapshot = await self.__workflow.aget_state(thread_config)  # type: ignore[arg-type]
        except Exception as exc:
            logger.warning(
                "partial_result_read_failed",
                task_id=str(task_id),
                error=str(exc),
            )
            return []

        raw = snapshot.values.get("result", []) or []
        out: list[ReviewIssue] = []
        for item in raw:
            if isinstance(item, ReviewIssue):
                out.append(item)
            elif isinstance(item, dict):
                out.append(ReviewIssue(**item))
        return out

    async def __handle_stream_event(
        self,
        event: object,
        on_partial: OnPartialFn,
        on_rules_total: OnRulesTotalFn | None,
    ) -> None:
        if not isinstance(event, dict):
            return

        if on_rules_total is not None:
            transform_update = event.get("transform_rules")
            if isinstance(transform_update, dict) and isinstance(
                transform_update.get("rules"),
                list,
            ):
                await on_rules_total(len(transform_update["rules"]))

        node_update = event.get("check_rule")
        if not isinstance(node_update, dict):
            return
        rule_issues = node_update.get("result")
        if not isinstance(rule_issues, list):
            return
        # Empty lists are emitted too: a clean rule still needs its
        # token usage flushed to the task row.
        await on_partial(rule_issues)

    async def ainvoke(  # noqa: PLR0913
        self,
        thesis: ThesisResponse,
        user_config: UserConfigResponse,
        task_id: UUID,
        on_partial: OnPartialFn,
        on_rules_total: OnRulesTotalFn | None = None,
        usage_callback: UsageMetadataCallbackHandler | None = None,
    ) -> list[ReviewIssue]:
        """Run the review graph, emitting per-rule results as they complete.

        `on_partial` is awaited after every `check_rule` node finishes with
        that rule's freshly produced issues (an empty list when the rule
        found nothing). Use it to persist incrementally so stop/pause/recover
        have an up-to-date partial available immediately, without mining
        LangGraph internals.

        `on_rules_total` is awaited once the number of rules to check is
        known: from the `transform_rules` update on a fresh run, or from the
        checkpointed state when resuming past that node.

        `usage_callback` is threaded to every model call in the run (rules,
        subagents, summarization) and accumulates `usage_metadata` per model.
        The caller owns it, so totals survive cancellation of this coroutine.

        Returns the full aggregated `result` list from the final graph state
        (which includes results from earlier supersteps when resuming).
        """
        logger.info(
            "review_started",
            thesis_id=str(thesis.id),
            user_id=str(user_config.user_id),
            task_id=str(task_id),
            custom_rules_provided=bool(user_config.custom_rules),
        )

        context = AgentContext(
            thesis_id=thesis.id,
            user_config=user_config,
        )

        title_label = thesis.title[:80]
        thread_config = {"configurable": {"thread_id": str(task_id)}}

        existing = await self.__checkpoint_manager.get_checkpointer().aget_tuple(
            thread_config,  # type: ignore[arg-type]
        )
        graph_input: ReviewState | None = (
            None if existing is not None else {"rules": [], "result": []}
        )

        if existing is not None:
            logger.info(
                "review_resumed_from_checkpoint",
                thesis_id=str(thesis.id),
                task_id=str(task_id),
            )
            if on_rules_total is not None:
                # `transform_rules` won't re-run past its checkpoint, so its
                # update never streams again; recover the total from state.
                # An empty list means the pause hit before `transform_rules`
                # committed — the node re-runs and streams the total below.
                snapshot = await self.__workflow.aget_state(thread_config)  # type: ignore[arg-type]
                checkpointed_rules = snapshot.values.get("rules") or []
                if checkpointed_rules:
                    await on_rules_total(len(checkpointed_rules))

        config: dict[str, Any] = {
            "configurable": {"thread_id": str(task_id)},
            "callbacks": [usage_callback] if usage_callback else [],
            "max_concurrency": self.__config.review_max_concurrency,
            "run_name": f"Review: {title_label}",
            "tags": [f"thesis:{title_label}"],
            "metadata": {
                "thesis_id": str(thesis.id),
                "thesis_title": thesis.title,
                "task_id": str(task_id),
                "user_id": str(user_config.user_id),
                "language": user_config.language.value,
            },
        }

        async with thesis_scope(self.__store, thesis):
            async for event in self.__workflow.astream(  # type: ignore[call-overload]
                input=graph_input,
                context=context,
                config=config,
                stream_mode="updates",
                durability="sync",
            ):
                await self.__handle_stream_event(event, on_partial, on_rules_total)

            final_state = await self.__workflow.aget_state(thread_config)  # type: ignore[arg-type]

        result = final_state.values.get("result", [])
        if not isinstance(result, list):
            logger.warning(
                "invalid_result_type",
                result_type=type(result).__name__,
                thesis_id=str(thesis.id),
            )
            return []

        # "review_completed" (with usage totals) is the runner's terminal
        # event; this one marks the graph run itself, which the chat
        # review_tool also drives without a runner.
        logger.info(
            "review_graph_completed",
            thesis_id=str(thesis.id),
            user_id=str(user_config.user_id),
            issues_found=len(result),
        )

        return result

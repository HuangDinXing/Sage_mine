import operator
from typing import Annotated, TypedDict

import structlog
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.types import Send

from agents.common.context import AgentContext
from agents.common.thesis_store import thesis_scope
from agents.review.exceptions import RuleConversionError
from agents.review.rule_agent import RuleAgent
from agents.review.rule_parser import parse_rules
from schemas import Rule
from schemas.review_task import ReviewIssue
from schemas.thesis.thesis import ThesisResponse
from schemas.user.user_config import UserConfigResponse

logger = structlog.get_logger()


class ReviewState(TypedDict):
    rules: list[Rule]
    result: Annotated[list[ReviewIssue], operator.add]


class CheckRulePayload(TypedDict):
    rule: Rule
    context: AgentContext


class Reviewer:
    def __init__(
        self,
        rule_agent: RuleAgent,
        store: BaseStore,
    ) -> None:
        self.__rule_agent = rule_agent
        self.__store = store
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

        workflow_builder.add_node("transform_rules", self.__transform_rules)  # type: ignore[call-overload]
        workflow_builder.add_node("check_rule", self.__check_rule)

        workflow_builder.add_edge(START, "transform_rules")

        workflow_builder.add_conditional_edges(
            "transform_rules",
            self.__map_rules,
        )

        workflow_builder.add_edge("check_rule", END)

        return workflow_builder.compile(store=self.__store)  # type: ignore[return-value]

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
        result = await self.__rule_agent.ainvoke(
            rule=state["rule"],
            context=state["context"],
        )

        return {"result": result}

    async def ainvoke(
        self,
        thesis: ThesisResponse,
        user_config: UserConfigResponse,
    ) -> list[ReviewIssue]:
        logger.info(
            "review_started",
            thesis_id=str(thesis.id),
            user_id=str(user_config.user_id),
            custom_rules_provided=bool(user_config.custom_rules),
        )

        context = AgentContext(thesis_id=thesis.id, user_config=user_config)

        title_label = thesis.title[:80]

        async with thesis_scope(self.__store, thesis):
            response = await self.__workflow.ainvoke(
                input={
                    "result": [],
                    "rules": [],
                },
                context=context,
                config={
                    "max_concurrency": 3,
                    "run_name": f"Review: {title_label}",
                    "tags": [f"thesis:{title_label}"],
                    "metadata": {
                        "thesis_id": str(thesis.id),
                        "thesis_title": thesis.title,
                        "user_id": str(user_config.user_id),
                        "language": user_config.language.value,
                    },
                },
            )

        result = response.get("result")
        if not isinstance(result, list):
            logger.warning(
                "invalid_result_type",
                result_type=type(result).__name__,
                thesis_id=str(thesis.id),
            )
            return []

        logger.info(
            "review_completed",
            thesis_id=str(thesis.id),
            user_id=str(user_config.user_id),
            issues_found=len(result),
        )

        return result

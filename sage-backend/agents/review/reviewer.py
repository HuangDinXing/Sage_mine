from typing import TYPE_CHECKING, Any

import structlog
from langchain_core.messages import HumanMessage
from langgraph.store.base import BaseStore

from agents.common.context import AgentContext
from schemas import Rule
from schemas.review_task import ReviewIssue

if TYPE_CHECKING:
    from agents.review.agent_builder import RuleAnalysisResponse

logger = structlog.get_logger()


class Reviewer:
    """Runs one rule analysis per call.

    Timeouts and failures are not handled here: the orchestrator's
    `check_rule` node owns both and converts them into localized error
    issues.
    """

    def __init__(self, store: BaseStore) -> None:
        self._store = store

    def __build_analysis_message(
        self,
        rule: Rule,
    ) -> HumanMessage:
        body = f"""\
**{rule.name}**
{rule.description}\
"""
        if rule.additional:
            body += (
                f"\n\n<additional_guidance>\n{rule.additional}\n</additional_guidance>"
            )
        return HumanMessage(body)

    def __create_agent(
        self,
        context: AgentContext,
    ) -> Any:
        # Deferred: agent_builder pulls in the deepagents/langchain agent
        # stack, which is too heavy for module import time.
        from agents.review.agent_builder import build_reviewer_agent  # noqa: PLC0415

        return build_reviewer_agent(context=context, store=self._store)

    async def ainvoke(
        self,
        rule: Rule,
        context: AgentContext,
    ) -> list[ReviewIssue]:
        if context.user_config.provider_config is None:
            msg = "Provider config is required for rule analysis"
            raise ValueError(msg)

        user_id = context.user_config.user_id
        thesis_id = context.thesis_id

        logger.info(
            "rule_analysis_started",
            rule=rule.name,
            user_id=str(user_id),
            thesis_id=str(thesis_id),
        )

        agent = self.__create_agent(context=context)

        result = await agent.ainvoke(
            input={
                "messages": [
                    self.__build_analysis_message(rule),
                ],
            },
            context=context,
            config={
                "max_concurrency": 10,
                "run_name": f"Rule: {rule.name}",
                "tags": [f"rule:{rule.name}"],
                "metadata": {
                    "rule_name": rule.name,
                    "rule_description": rule.description[:200],
                    "thesis_id": str(thesis_id),
                    "user_id": str(user_id),
                    "language": context.user_config.language.value,
                },
            },
        )

        response: RuleAnalysisResponse = result["structured_response"]

        logger.info(
            "rule_analysis_completed",
            rule=rule.name,
            user_id=str(user_id),
            thesis_id=str(thesis_id),
            issues_found=len(response.issues),
        )

        return [
            ReviewIssue(rule_type=rule.name, **issue.model_dump())
            for issue in response.issues
        ]

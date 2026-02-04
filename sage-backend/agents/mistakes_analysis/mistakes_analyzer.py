import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send

from agents.common.context import AgentContext
from agents.mistakes_analysis.exceptions import RuleConversionError
from agents.mistakes_analysis.rule_agent import RuleAgent
from agents.mistakes_analysis.rule_parser import parse_rules
from models import Rule
from models.analysis_task import ThesisMistake
from utils.logging_config import get_logger

logger = get_logger(__name__)


class MistakesAnalysisState(TypedDict):
    rules: list[Rule]
    result: Annotated[list[ThesisMistake], operator.add]


class MistakesAnalyzer:
    def __init__(
        self,
        rule_agent: RuleAgent,
    ) -> None:
        self.__rule_agent = rule_agent
        self.__workflow = self.__create_workflow()

    def __create_workflow(
        self,
    ) -> CompiledStateGraph[
        MistakesAnalysisState,
        AgentContext,
        MistakesAnalysisState,
        MistakesAnalysisState,
    ]:
        workflow_builder = StateGraph(
            MistakesAnalysisState,
            context_schema=AgentContext,
        )

        workflow_builder.add_node("transform_rules", self.__transform_rules)  # type: ignore[arg-type]
        workflow_builder.add_node("check_rule", self.__check_rule)  # type: ignore[type-var]

        workflow_builder.add_edge(START, "transform_rules")

        workflow_builder.add_conditional_edges(
            "transform_rules",
            self.__map_rules,
        )

        workflow_builder.add_edge("check_rule", END)

        return workflow_builder.compile()  # type: ignore[return-value]

    def __transform_rules(
        self,
        _: MistakesAnalysisState,
        runtime: Runtime[AgentContext],
    ) -> MistakesAnalysisState:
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
        state: MistakesAnalysisState,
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
        state: dict[str, Any],
    ) -> dict[str, Any]:
        rule = state.get("rule")
        context = state.get("context")

        if not isinstance(rule, Rule):
            msg = "Invalid rule"
            raise TypeError(msg)
        if not isinstance(context, AgentContext):
            msg = "Invalid context"
            raise TypeError(msg)

        result = await self.__rule_agent.ainvoke(
            rule=rule,
            context=context,
        )

        return {"result": result}

    async def ainvoke(self, context: AgentContext) -> list[ThesisMistake]:
        return []
        logger.info(
            "mistakes_analysis_started",
            thesis_id=str(context.thesis.id),
            user_id=str(context.user_config.user_id),
            custom_rules_provided=bool(context.user_config.custom_rules),
        )

        response = await self.__workflow.ainvoke(
            input={
                "result": [],
                "rules": [],
            },
            context=context,
            config={
                "max_concurrency": 3,
            },
        )

        result = response.get("result")
        if not isinstance(result, list):
            logger.warning(
                "invalid_result_type",
                result_type=type(result).__name__,
                thesis_id=str(context.thesis.id),
            )
            return []

        logger.info(
            "mistakes_analysis_completed",
            thesis_id=str(context.thesis.id),
            user_id=str(context.user_config.user_id),
            mistakes_found=len(result),
        )

        return result

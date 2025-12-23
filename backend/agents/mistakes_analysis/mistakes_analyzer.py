import operator
from typing import Annotated, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send

from agents.common.context import AgentContext
from agents.mistakes_analysis.models import Rule, ThesisMistake
from agents.mistakes_analysis.rule_agent import RuleAgent
from agents.mistakes_analysis.rule_parser import parse_rules
from models.thesis.thesis import Thesis
from utils import logger


class MistakesAnalysisState(TypedDict):
    result: Annotated[list[ThesisMistake], operator.add]


class MistakesAnalyzer:
    def __init__(
        self,
        rule_agent: RuleAgent,
    ) -> None:
        self.__rule_agent = rule_agent
        self.__rules = parse_rules()

        if not self.__rules:
            logger.warning("No rules to process")

        self.__workflow = self.__create_workflow()

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(
            MistakesAnalysisState,
            context_schema=AgentContext,
        )

        workflow_builder.add_node("check_rule", self.__check_rule)

        workflow_builder.add_conditional_edges(
            START,
            self.__map_rules,
            ["check_rule"],
        )
        workflow_builder.add_edge("check_rule", END)

        return workflow_builder.compile()

    def __map_rules(
        self,
        _state: MistakesAnalysisState,
        runtime: Runtime[AgentContext],
    ) -> list[Send]:
        return [
            Send(
                "check_rule",
                {
                    "rule": rule,
                    "thesis": runtime.context.thesis,
                    "user_id": runtime.context.user_id,
                    "api_key": runtime.context.api_key,
                    "language": runtime.context.language,
                },
            )
            for rule in self.__rules
        ]

    async def __check_rule(
        self,
        state: dict,
    ) -> MistakesAnalysisState:
        rule: Rule = state.get("rule")
        thesis: Thesis = state.get("thesis")
        user_id: UUID = state.get("user_id")
        api_key: str = state.get("api_key")
        language = state.get("language")

        result = await self.__rule_agent.ainvoke(
            rule=rule,
            thesis=thesis,
            user_id=user_id,
            api_key=api_key,
            language=language,
        )

        return {"result": result}

    async def ainvoke(self, context: AgentContext) -> list[ThesisMistake]:
        response = await self.__workflow.ainvoke(
            input={
                "result": [],
            },
            context=context,
            config={
                "max_concurrency": 5,
            },
        )

        return response.get("result")

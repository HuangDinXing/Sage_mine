import operator
from typing import Annotated, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send

from agents.common.context import AgentContext
from agents.mistakes_analysis.exceptions import RuleConversionError
from agents.mistakes_analysis.models import ThesisMistake
from agents.mistakes_analysis.rule_agent import RuleAgent
from agents.mistakes_analysis.rule_parser import (
    parse_rules,
    parse_rules_from_string,
)
from models.rules import Rule
from models.thesis.thesis import Thesis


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

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(
            MistakesAnalysisState,
            context_schema=AgentContext,
        )

        workflow_builder.add_node("transform_rules", self.__transform_rules)
        workflow_builder.add_node("map_rules", self.__map_rules)
        workflow_builder.add_node("check_rule", self.__check_rule)

        workflow_builder.add_conditional_edges(
            START,
            self.__transform_rules,
            ["map_rules"],
        )

        workflow_builder.add_conditional_edges(
            "map_rules",
            self.__map_rules,
            ["check_rule"],
        )

        workflow_builder.add_edge("check_rule", END)

        return workflow_builder.compile()

    def __transform_rules(
        self,
        _: MistakesAnalysisState,
        runtime: Runtime[AgentContext],
    ) -> list[Send]:
        custom = runtime.context.custom_rules

        try:
            rules = parse_rules_from_string(custom) if custom else parse_rules()
        except Exception as exc:
            msg = "Unable to convert rules"
            raise RuleConversionError(msg) from exc

        return [Send("map_rules", {"rules": rules})]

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
                    "thesis": runtime.context.thesis,
                    "user_id": runtime.context.user_id,
                    "api_key": runtime.context.api_key,
                    "language": runtime.context.language,
                },
            )
            for rule in rules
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
                "rules": [],
            },
            context=context,
            config={
                "max_concurrency": 5,
            },
        )

        return response.get("result")

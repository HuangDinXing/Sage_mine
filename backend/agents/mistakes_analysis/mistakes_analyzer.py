from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

from agents.mistakes_analysis.rule_agent import RuleAgent
from agents.mistakes_analysis.rule_parser import parse_rules
from agents.mistakes_analysis.state import MistakesAnalysisState, Rule, ThesisMistake
from utils import logger


class MistakesAnalyzer:
    def __init__(
        self,
        rule_agent: RuleAgent,
    ) -> None:
        self.__rule_agent = rule_agent
        self.__workflow = self.__create_workflow()
        self.__rules = self.__parse_rules()

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(MistakesAnalysisState)

        workflow_builder.add_node("check_rule", self.__check_rule)

        workflow_builder.add_conditional_edges(
            START,
            self.__map_rules,
            ["check_rule"],
        )
        workflow_builder.add_edge("check_rule", END)

        return workflow_builder.compile()

    def __parse_rules(self) -> list[Rule]:
        try:
            rules = parse_rules()
            logger.info(f"Parsed {len(rules)} rules for analysis")
            return rules
        except Exception as e:
            logger.error(f"Failed to parse rules: {e!s}", exc_info=True)
            return []

    def __map_rules(self, state: MistakesAnalysisState) -> list[Send]:
        """Map rules to parallel execution using Send (Map phase of Map-Reduce)."""
        rules = state.get("rules", [])
        thesis_id = state.get("thesis_id")

        if not rules:
            logger.warning("No rules to process")
            return []

        logger.info(f"Mapping {len(rules)} rules for parallel execution")

        return [
            Send(
                "check_rule",
                {
                    "rule": rule,
                    "thesis_id": thesis_id,
                },
            )
            for rule in rules
        ]

    async def __check_rule(self, state: dict) -> MistakesAnalysisState:
        """Check thesis against a single rule."""
        rule: Rule = state.get("rule")
        thesis_id: str = state.get("thesis_id")

        try:
            logger.info(f"Checking rule: {rule.name}")

            result = await self.__rule_agent.ainvoke(
                rule=rule,
                thesis_id=thesis_id,
            )

            logger.info(
                f"Completed checking rule: {rule.name} with {len(result)} error(s)",
            )

            return {"result": result}
        except Exception as e:
            logger.error(
                f"Failed to check rule: {rule.name}. Error: {e!s}",
                exc_info=True,
            )
            return {"result": []}

    async def ainvoke(self, thesis_id: str) -> list[ThesisMistake]:
        """Analyze thesis and return list of detected mistakes.

        Args:
            thesis_id: ID of the thesis to analyze

        Returns:
            List of detected thesis mistakes

        Raises:
            Exception: If analysis fails
        """
        try:
            logger.info(f"Starting mistakes analysis for thesis id: {thesis_id}")

            initial_state: MistakesAnalysisState = {
                "thesis_id": thesis_id,
                "rules": self.__rules,
                "result": [],
            }

            result = await self.__workflow.ainvoke(
                input=initial_state,
                config={"max_concurrency": 10},
            )

            mistakes = result.get("result", [])

            logger.info(
                f"Completed mistakes analysis for thesis id: {thesis_id}, "
                f"found {len(mistakes)} error(s)",
            )

            return mistakes
        except Exception as e:
            error_msg = (
                f"Mistakes analysis failed for thesis id: {thesis_id}. Error: {e!s}"
            )
            logger.error(error_msg, exc_info=True)
            raise

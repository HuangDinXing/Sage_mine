from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

from agents.mistakes_analysis.rule_agent import RuleAgent
from agents.mistakes_analysis.rule_parser import parse_rules
from agents.mistakes_analysis.state import MistakesAnalysisState, Rule, ThesisMistake
from models.thesis import Thesis
from utils import logger

PARALLEL_BATCH_SIZE = 5

ANALYSIS_REPORT_TEMPLATE = """
### **錯誤類型:**
{rule_type}

### **錯誤位置:**
{location}

### **錯誤解釋:**
{explanation}

### **修改建議:**
{suggestion}

{original_content}

{modified_content}

---
"""


class MistakesAnalyzer:
    def __init__(
        self,
        rule_agent: RuleAgent,
    ) -> None:
        self.__rule_agent = rule_agent
        self.__workflow = self.__create_workflow()

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(MistakesAnalysisState)

        workflow_builder.add_node("parse_rules", self.__parse_rules_node)
        workflow_builder.add_node("process_rule", self.__process_rule_node)
        workflow_builder.add_node("aggregate", self.__aggregate_node)

        workflow_builder.add_edge(START, "parse_rules")
        workflow_builder.add_conditional_edges(
            "parse_rules",
            self.__distribute_rules,
            ["process_rule"],
        )
        workflow_builder.add_edge("process_rule", "aggregate")
        workflow_builder.add_edge("aggregate", END)

        return workflow_builder.compile()

    def __parse_rules_node(self, state: MistakesAnalysisState) -> MistakesAnalysisState:
        try:
            rules = parse_rules()
            logger.info(f"Parsed {len(rules)} rules for analysis")
            return {"rules": rules}
        except Exception as e:
            logger.error(f"Failed to parse rules: {e!s}", exc_info=True)
            return {"rules": [], "final_report": f"規則解析失敗: {e!s}"}

    def __distribute_rules(self, state: MistakesAnalysisState) -> list[Send]:
        rules = state.get("rules")
        thesis_id = state.get("thesis_id")

        if not rules:
            logger.warning("No rules to distribute")
            return []

        send_commands = []

        # Process rules in batches
        for i in range(0, len(rules), PARALLEL_BATCH_SIZE):
            batch = rules[i : i + PARALLEL_BATCH_SIZE]
            batch_num = i // PARALLEL_BATCH_SIZE + 1
            logger.info(
                f"Distributing batch {batch_num}: {len(batch)} rules "
                f"(rules {i + 1}-{min(i + PARALLEL_BATCH_SIZE, len(rules))})",
            )

            send_commands.extend(
                [
                    Send(
                        "process_rule",
                        {
                            "rule": rule,
                            "thesis_id": thesis_id,
                        },
                    )
                    for rule in batch
                ],
            )

        logger.info(f"Created {len(send_commands)} parallel rule processing tasks")

        return send_commands

    async def __process_rule_node(
        self,
        state: dict,
    ) -> MistakesAnalysisState:
        rule: Rule = state.get("rule")
        thesis_id: str = state.get("thesis_id")

        try:
            logger.info(f"Processing rule: {rule.name}")

            results = await self.__rule_agent.ainvoke(
                rule=rule,
                thesis_id=thesis_id,
            )

            logger.info(
                f"Completed processing rule: {rule.name} with {len(results)} error(s)",
            )

            return {"rule_results": results}
        except Exception as e:
            logger.error(
                f"Failed to process rule: {rule.name}. Error: {e!s}",
                exc_info=True,
            )
            return {"rule_results": []}

    def __aggregate_node(self, state: MistakesAnalysisState) -> dict:
        rule_results = state.get("rule_results")

        logger.info(f"Aggregating results from {len(rule_results)} rules")

        report = self.__generate_report(rule_results)

        logger.info("Final report generated")

        return {"final_report": report}

    def __generate_report(self, results: list[ThesisMistake]) -> str:
        if not results:
            return "在您的論文中沒有發現任何錯誤，沒有需要修改的地方。"

        report_parts = ["# 論文錯誤分析報告\n"]

        for i, result in enumerate(results, start=1):
            report_parts.append(f"## 錯誤 {i}\n")

            original_content = (
                f"""#### **修改前:**
```markdown
{result.original_content}
```"""
                if result.original_content
                else ""
            )

            modified_content = (
                f"""#### **修改後:**
```markdown
{result.modified_content}
```"""
                if result.modified_content
                else ""
            )

            report_parts.append(
                ANALYSIS_REPORT_TEMPLATE.format(
                    rule_type=result.rule_type,
                    location=result.location,
                    explanation=result.explanation,
                    suggestion=result.suggestion,
                    original_content=original_content,
                    modified_content=modified_content,
                ),
            )

        return "\n".join(report_parts)

    async def ainvoke(self, thesis: Thesis) -> str:
        try:
            logger.info(f"Starting mistakes analysis for thesis: {thesis.title}")

            initial_state: MistakesAnalysisState = {
                "thesis_id": str(thesis.id),
                "rules": [],
                "rule_results": [],
                "final_report": "",
            }

            result = await self.__workflow.ainvoke(initial_state)

            final_report = result["final_report"]

            logger.info(f"Completed mistakes analysis for thesis: {thesis.title}")

            return final_report
        except Exception as e:
            error_msg = (
                f"Mistakes analysis failed for thesis: {thesis.title}. Error: {e!s}"
            )
            logger.error(error_msg, exc_info=True)
            return error_msg

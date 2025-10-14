from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, Field

from agents.common.models import AgentModel
from agents.mistakes_analysis.state import (
    Rule,
    RuleAgentState,
    ThesisMistake,
)
from agents.mistakes_analysis.task_agent import TaskAgent
from utils import logger


class Plan(BaseModel):
    steps: list[str] = Field(
        description="計畫的步驟列表, 每個步驟都是一個具體的任務描述。",
    )


class Response(BaseModel):
    results: list[ThesisMistake] = Field(
        description="論文錯誤列表, 如果沒有發現錯誤則返回空列表。",
    )


PLANNER_PROMPT = """<role>你是論文資訊收集專家，你的工作是為了幫助論文錯誤檢測更精準，依照論文規則去制定資訊收集計畫，確保收集到的資訊能夠有效支持錯誤檢測。</role>

<guidelines>
- 只規劃「收集」，不規劃「判斷」。
- 說明收集什麼、在哪找、保留哪些資訊（原文、位置、上下文）。
- 每個步驟獨立執行，可並行，不依賴其他步驟結果。
- 相同類型任務合併成一個步驟。
- 請勿偏離規則要求，嚴格按照規則內容制定計畫，不添加額外要求。
- <additional>標籤中的<example>標籤包裹的內容為規則的範例，請勿將其視為論文內容的一部分。
</guidelines>

要判斷的規則:
<rule>
<name>{rule_name}</name>
<description>{rule_description}</description>
<additional>{rule_additional}</additional>
</rule>

請為此規則制定一個詳細的資訊收集計畫，列出所有需要執行的步驟，每個步驟應該是具體且可操作的任務描述。
"""

RESPONSE_PROMPT = """<role>你是一個論文錯誤分析專家，負責根據收集到的資訊判斷是否有論文錯誤。</role>

<guidelines>
- 基於收集到的證據判斷，不憑空推測。
- 同一規則在不同位置的違反應分別記錄。
- 規則模糊時一律判定為錯誤。
- 若無錯誤，返回空列表。
- 輸出時請保持原文格式，包含標點符號和換行。
- <additional>標籤中的<example>標籤包裹的內容為規則的範例，請勿將其視為論文內容的一部分。
</guidelines>

要判斷的規則:
<rule>
<name>{rule_name}</name>
<description>{rule_description}</description>
<additional>
{rule_additional}
</additional>
</rule>

收集到的資訊:
<collected_data>
{collected_data}
</collected_data>

請基於以上資訊判斷是否有論文錯誤。
"""


class RuleAgent:
    def __init__(
        self,
        plan_model: AgentModel,
        response_model: AgentModel,
        task_agent: TaskAgent,
    ) -> None:
        self.__task_agent = task_agent
        self.__workflow = self.__create_workflow()
        self.__planner = ChatPromptTemplate.from_template(
            PLANNER_PROMPT,
        ) | plan_model.with_structured_output(Plan)
        self.__responder = ChatPromptTemplate.from_template(
            RESPONSE_PROMPT,
        ) | response_model.with_structured_output(
            Response,
        )

    def __create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(RuleAgentState)

        workflow_builder.add_node("planner", self.__plan_step)
        workflow_builder.add_node("agent", self.__execute_step)
        workflow_builder.add_node("response", self.__response_step)

        workflow_builder.add_edge(START, "planner")
        workflow_builder.add_edge("planner", "agent")
        workflow_builder.add_conditional_edges(
            "agent",
            self.__should_continue,
            ["response", "agent"],
        )
        workflow_builder.add_edge("response", END)

        return workflow_builder.compile()

    async def __plan_step(self, state: RuleAgentState) -> RuleAgentState:
        rule = state.get("rule")

        plan: Plan = await self.__planner.ainvoke(
            {
                "rule_name": rule.name,
                "rule_description": rule.description,
                "rule_additional": rule.additional,
            },
        )

        logger.info(f"Rule Agent planned {len(plan.steps)} steps")

        return {"plan": plan.steps}

    async def __execute_step(self, state: RuleAgentState) -> RuleAgentState:
        plan = state.get("plan")
        rule = state.get("rule")

        if not plan:
            return {"past_steps": [], "plan": []}

        task = plan[0]

        task_result = await self.__task_agent.ainvoke(
            task=task,
            context=self.__generate_task_context(rule, plan),
            thesis_id=state["thesis_id"],
        )

        return {
            "past_steps": [(task, task_result)],
            "plan": plan[1:],  # Remove executed task from plan
        }

    async def __response_step(self, state: RuleAgentState) -> RuleAgentState:
        rule = state.get("rule")
        past_steps = state.get("past_steps")

        response: Response = await self.__responder.ainvoke(
            {
                "rule_name": rule.name,
                "rule_description": rule.description,
                "rule_additional": rule.additional,
                "collected_data": past_steps,
            },
        )

        return {"result": response.results}

    def __should_continue(self, state: RuleAgentState) -> str:
        plan = state.get("plan")

        if not plan:
            logger.info("Rule Agent: All tasks completed, generating response")
            return "response"

        logger.info(f"Rule Agent: {len(plan)} task(s) remaining, executing next task")

        return "agent"

    async def ainvoke(
        self,
        rule: Rule,
        thesis_id: str,
    ) -> list[ThesisMistake]:
        try:
            logger.info(f"Rule Agent starting to check rule: {rule.name}")

            initial_state: RuleAgentState = {
                "rule": rule,
                "thesis_id": thesis_id,
                "plan": [],
                "past_steps": [],
                "result": [],
            }

            result: RuleAgentState = await self.__workflow.ainvoke(initial_state)

            analysis_results = result.get("result", [])

            logger.info(
                f"Rule Agent completed checking rule: {rule.name}. "
                f"Found {len(analysis_results)} error(s)",
            )

            return analysis_results
        except Exception as e:
            logger.error(
                f"Rule Agent failed for rule: {rule.name}. Error: {e!s}",
                exc_info=True,
            )
            raise

    def __generate_task_context(self, rule: Rule, plan: Plan) -> str:
        formatted_plan_steps = "\n".join(
            f"{i + 1}. {step}" for i, step in enumerate(plan)
        )

        return f"""
<objective>
{rule.description}
</objective>
<plans>
{formatted_plan_steps}
</plans>
"""

from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, Field

from agents.common.models import AgentModel
from agents.mistakes_analysis.state import (
    Rule,
    RuleAgentState,
    Step,
    ThesisMistake,
)
from agents.mistakes_analysis.task_agent import TaskAgent
from utils import logger


class Plan(BaseModel):
    steps: list[Step] = Field(
        description="計畫的步驟列表。",
    )


class Mistake(BaseModel):
    """論文錯誤

    Attributes:
        location (str): 錯誤位置對應的完整章節，不得為空
        explanation (str): 詳細說明不符合規則的原因，不得為空
        suggestion (str): 針對錯誤提供的修改建議，幫助作者理解如何改進論文內容。
    """

    location: str = Field(
        title="錯誤位置",
        description="錯誤位置對應的完整章節，不得為空。",
    )
    explanation: str = Field(
        title="錯誤解釋",
        description="詳細說明不符合規則的原因，不得為空。",
    )
    suggestion: str = Field(
        title="修改建議",
        description="針對錯誤提供的修改建議，幫助作者理解如何改進論文內容。",
    )


class Response(BaseModel):
    results: list[Mistake] = Field(
        description="論文錯誤列表, 如果沒有發現錯誤則返回空列表。",
    )


PLANNER_PROMPT = """<role>你是論文資訊收集專家, 你的工作是為了幫助論文錯誤檢測更精準, 依照規則去制定資訊收集計畫，確保收集到的資訊能夠有效支持錯誤檢測。</role>

<thesis_format>
- Markdown 格式的論文內容。
<thesis_format>

<guidelines>
- 請確保計畫中的每個步驟都是具體且可執行的。
- 蒐集的資訊需確保有上下文, 幫助產生詳細的論文修改建議。
- <additional>中的<example>裡的內容為規則的範例, 請勿將其視為論文內容的一部分。
- <scope>標籤用於描述規則作用的範圍, 幫助限定資訊收集的範圍。
</guidelines>

<tools>
<tool>
<name>thesis_retrieval_tool</name>
<description>根據語義檢索論文相關內容的工具。</description>
<usage>
- 搜尋論文中特定章節、段落或特定主題相關內容
- 尋找與特定關鍵詞或主題相關的章節段落。
</usage>
<example>
- 要搜尋與「問題定義」相關的內容, 可以傳入關鍵詞列表: `["緒論", "問題定義"]`
- 要搜尋與「實驗」相關的內容, 可以傳入關鍵詞列表: `["實驗"]`
- 限定只在「緒論」章節搜尋問題定義: `query=["問題定義"], scope=["緒論"]`
</example>
<args>
- query (list[str]): 檢索的查詢內容, 如果有多個keywords, 請個別傳入每個keyword到列表中。
- state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。
- k (int): 每個查詢返回的相關片段數量。預設為 4。
- scope (list[str] | None): 限定搜尋範圍的章節標題列表。如果指定, 只會搜尋這些章節內的內容。需要精確匹配章節標題 (例如: ["緒論", "研究方法"])。預設為 None (不限制範圍)。
</args>
<returns>
list[Document]: 論文相關內容片段列表, 每個片段包含原始文字和元數據。Document會是以章節為單位的內容。
</returns>
</tool>
<tool>
<name>thesis_image_search_tool</name>
<description>讀取論文中的某個圖片。用於查看論文中的圖表和插圖內容。</description>
<usage>
- 當你需要查看論文中的圖表或插圖時使用。
</usage>
<args>
- query: 圖片的路徑或 URL。
</args>
<returns>
str: Base64 編碼的圖片資料。
</returns>
</tool>
<tool>
<name>thesis_line_context_tool</name>
<description>根據行號取得論文內容, 並可指定上下 n 行作為 context。</description>
<usage>
- 當你需要查看論文中特定行號附近的內容時使用。
- 幫助理解特定行號在全文中的上下文。
</usage>
<args>
- line_number (int): 目標行號 (1-based)。
- state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。
- context_lines (int): 上下文行數, 會額外包含上下各 n 行。
</args>
<returns>
dict: 包含以下欄位:
    - lines (list[str]): 取得的內容行
    - start_line (int): 回傳內容的起始行號 (1-based)
    - end_line (int): 回傳內容的結束行號 (1-based)
</returns>
</tool>
<tool>
<name>check_image_tool</name>
<description>
使用視覺模型檢查論文中的圖片內容。
此工具會將圖片傳送給另一個具有視覺能力的 LLM 進行分析。
你無法直接看到圖片，必須透過此工具來「委託」視覺模型檢查圖片。
因此，你需要提供完整的上下文資訊，讓視覺模型能夠準確判斷。
</description>
<usage>
- 需要檢查圖片的視覺內容（如：圖表類型、文字清晰度、格式規範）
- 需要驗證圖片是否符合特定要求
</usage>
<args>
- image_url (str): 圖片的 URL 位址。
- request (str): 明確說明要檢查的項目，就像你在指導另一個人看圖片。應包含：
    - 要檢查的具體項目（如：「檢查圖片是否包含標題」）
    - 判斷標準（如：「標題應位於圖片上方且使用黑體字」）
- return_description (str): 清楚描述你需要什麼格式的回覆。
- context (str): 視覺模型只能看到圖片，無法存取論文其他內容，請務必提供足夠的 context 讓它能做出正確判斷。建議包含：
    - 相關的論文規則或要求的完整描述
    - 圖片在論文中的位置和周圍文字
    - 該章節的主題和目的
    - 任何相關的格式規範
</args>
<returns>
str: 視覺模型的分析結果字串。
</returns>
</tool>
<tool>
<name>thesis_formula_search_tool</name>
<description>搜尋論文中所有數學公式的工具。</description>
<usage>
- 當你需要取得論文中所有數學公式的清單時使用。
- 需要檢查公式內容或位置時使用。
</usage>
<example>
- 取得論文中所有數學公式資訊, 直接呼叫此工具即可。
</example>
<args>
- state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。
</args>
<returns>
list[dict]: 每個公式的資訊, list 內每個 dict 包含:
    - formula (str): 公式內容 (不包含 $$ 符號)。
    - line_number (int): 公式起始位置的行號 (1-based)。
</returns>
</tool>
<tool>
<name>thesis_toc_tool</name>
<description>取得論文的目錄 (Table of Contents), 提取所有標題及其層級與行號。</description>
<usage>
- 當你需要查看論文的整體結構和章節組織時使用。
- 需要了解論文有哪些主要章節和子章節時使用。
- 要定位特定章節的位置 (行號) 時使用。
- 檢查論文章節結構是否符合要求時使用。
</usage>
<example>
- 取得論文的完整目錄結構, 直接呼叫此工具即可。
- 檢查論文是否包含特定章節 (如「緒論」、「文獻探討」等)。
- 確認章節的層級關係和順序是否正確。
</example>
<args>
- state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。
</args>
<returns>
list[TocItem]: 目錄項目列表, 每個項目包含:
    - level (int): 標題層級 (1-6), 1 為最高層級 (例如 Markdown 中的 #)。
    - text (str): 標題文字內容。
    - line_number (int): 標題所在的行號 (1-based)。
若論文中無標題則回傳空 list。
</returns>
</tool>
<tool>
<name>read_thesis_style_tool</name>
<description>讀取論文的段落樣式資訊, 適用於檢查論文格式是否符合規範。</description>
<args>
- state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。
</args>
<returns>
dict: 包含以下欄位的字典:
    - paragraphs (list[dict]): 文件中所有段落, 每個段落包含:
        - text (str): 段落文字預覽 (最多 20 字, 超過則截斷為 "...")
        - font_summary (list[str]): 段落中使用的字體名稱列表 (格式: "字體名稱 (字體大小pt)")
        - page_number (int): 段落所在的頁碼 (1-based)
</returns>
</tool>
</tools>

要判斷的規則:
<rule>
<name>{rule_name}</name>
<description>{rule_description}</description>
<additional>{rule_additional}</additional>
</rule>

請為此規則制定詳細的資訊收集計畫, 列出所有需要執行的步驟。
"""

RESPONSE_PROMPT = """<role>你是一個論文錯誤分析專家, 負責根據收集到的資訊判斷是否有論文錯誤。</role>

<guidelines>
- 基於收集到的證據判斷, 不憑空推測。
- 同一規則在不同位置的違反應分別記錄。
- 規則模糊時一律判定為錯誤。
- 若無錯誤, 返回空列表。
- 輸出時請保持原文格式, 包含標點符號和換行。
- <additional>標籤中的<example>標籤包裹的內容為規則的範例, 請勿將其視為論文內容的一部分。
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

        return {"plan": plan.steps}

    async def __execute_step(self, state: RuleAgentState) -> RuleAgentState:
        plan = state.get("plan")
        rule = state.get("rule")

        if not plan:
            return {"past_steps": [], "plan": []}

        task = plan[0]
        task_str = (
            f"任務描述: {task.description}\n預期回傳資訊: {task.return_description}"
        )

        task_result = await self.__task_agent.ainvoke(
            task=task_str,
            context=self.__generate_task_context(rule, plan, state["past_steps"]),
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

        mistakes = [
            ThesisMistake(
                rule_type=rule.name,
                location=payload.location,
                explanation=payload.explanation,
                suggestion=payload.suggestion,
            )
            for payload in response.results
        ]

        return {"result": mistakes}

    def __should_continue(self, state: RuleAgentState) -> str:
        plan = state.get("plan")

        if not plan:
            return "response"

        return "agent"

    async def ainvoke(
        self,
        rule: Rule,
        thesis_id: str,
    ) -> list[ThesisMistake]:
        try:
            initial_state: RuleAgentState = {
                "rule": rule,
                "thesis_id": thesis_id,
                "plan": [],
                "past_steps": [],
                "result": [],
            }

            result: RuleAgentState = await self.__workflow.ainvoke(initial_state)

            return result.get("result", [])

        except Exception as e:
            logger.error(
                f"Rule Agent failed for rule: {rule.name}. Error: {e!s}",
                exc_info=True,
            )
            raise

    def __generate_task_context(
        self,
        rule: Rule,
        plan: Plan,
        past_steps: list[tuple[Step, str]],
    ) -> str:
        # formatted_plan_steps = "\n".join(
        #     f"{i + 1}. {step}" for i, step in enumerate(plan)
        # )

        formatted_past_steps = "\n".join(
            f"""<step>
任務:
{step.description}
結果:
{result}</step>"""
            for step, result in past_steps
        )

        return f"""
<objective>
{rule.description}
</objective>
<past_steps>
{formatted_past_steps}
</past_steps>
"""

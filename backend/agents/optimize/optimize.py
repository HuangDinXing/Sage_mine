"""
This module defines the state and graph for the thesis optimization agent.
"""

from typing import Annotated, TypedDict

from langchain.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import InjectedState

from models.base import ChatbotState
from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService

# --- Constants and Configuration ---

OPTIMIZE_RULES_PATH = "/app/agents/optimize/prompts/optimize-guide.md"


# --- Prompts ---

HUMAN_PROMPT_TEMPLATE = """請根據系統提示中定義的角色與指南，對「待優化的論文內容」進行分析，並嚴格遵循「輸出格式要求」來產生一份完整的「論文優化分析報告」。

<output_instructions>
## 思考鏈 (Chain of Thought)
在產生最終報告前，請先在腦中一步步思考：
1.  **閱讀與理解**：我已經仔細閱讀了「論文優化指南」和「待優化的論文內容」。
2.  **逐章分析**：我會從緒論開始，一章一章地將論文內容與指南中的規則進行比對。
3.  **記錄問題**：對於每個章節，我會記下所有不符合規則的地方。
4.  **草擬建議**：針對每個問題，我會構思具體的修改建議，並使用 `diff` 格式來呈現。
5.  **格式化報告**：我會將所有分析和建議整理成指定的 Markdown 格式。如果沒有發現任何問題，我就會輸出預設的無問題回覆。
6.  **最終審查**：在輸出前，我會再次檢查報告的格式是否完全符合要求，確保沒有遺漏。

---

## 輸出格式規則
請嚴格遵循以下格式，僅針對需要改進的部分產生一份 Markdown 格式的分析報告。

```markdown
# 論文優化分析報告

## 章節分析與改進建議

### 1. [章節名稱，例如：緒論]

**問題分析：**
[此處清晰地說明該章節在哪個部分不符合「論文優化指南」中的哪一條規則。]

**修改建議：**
[針對上述問題，提供具體的文字修改建議。請將建議修改的內容放入 Markdown 的 diff 語法塊中。]

---

### 2. [下一個需要改進的章節名稱]
...
```

## 修改建議的 `diff` 語法規則
- `-` (減號) 代表建議刪除或修改前的原文。
- `+` (加號) 代表建議新增或修改後的文字。

---

## 無問題時的輸出範例
如果經過分析後，你認為論文內容完全符合所有優化指南，沒有任何需要修改的地方，請**僅**回覆以下這句話，不要有任何其他多餘的文字：

`您的論文內容基本符合優化指南，沒有發現需要修改的地方。`
</output_instructions>

---

<thesis_to_analyze>
### 論文標題：{thesis_title}
### 關鍵字：{thesis_keywords}

{thesis_content}
</thesis_to_analyze>
"""

TOOL_PROMPT = """學術論文優化工具

## 調用時機
- 用戶請求優化論文內容
- 需要改進論文的結構、語言表達或學術規範
- 要求提升論文的專業性和嚴謹性

## 功能特點
- 基於專業學術寫作規範進行優化
- 保持原有格式和結構完整性
- 改善語言表達和邏輯連貫性
- 確保學術誠信和內容準確性

## 注意事項
- 不會改變研究內容、數據或結論
- 嚴格保持 Markdown 和 LaTeX 格式
- 專注於表達優化而非內容創造
"""


# --- State Definition ---


class OptimizeState(TypedDict):
    """State for the optimization workflow"""

    thesis: PydanticThesis
    optimized_content: str


# --- Class Definition ---


class Optimize(BaseService):
    """
    A class to encapsulate the thesis optimization workflow, similar to the SelfRag agent.
    """

    def __init__(self):
        super().__init__()
        self._optimization_rules = self._load_optimization_rules()
        self._workflow = self._create_workflow()

    def _load_optimization_rules(self) -> str:
        """Load optimization rules from markdown file."""
        try:
            with open(OPTIMIZE_RULES_PATH, "r", encoding="utf-8") as file:
                return file.read()
        except FileNotFoundError:
            self.logger.warning(
                f"Optimization rules file not found at {OPTIMIZE_RULES_PATH}"
            )
            return "使用一般的學術寫作優化原則。"

    def _create_workflow(self) -> CompiledStateGraph:
        """Create the optimization workflow graph."""
        workflow_builder = StateGraph(OptimizeState)
        workflow_builder.add_node("optimizer", self._run_optimizer)
        workflow_builder.add_edge(START, "optimizer")
        workflow_builder.add_edge("optimizer", END)
        return workflow_builder.compile()

    def run(self, thesis: PydanticThesis) -> str:
        """
        Run the optimization workflow for a given thesis.
        """
        self.logger.info("Starting thesis optimization workflow")
        initial_state: OptimizeState = {
            "thesis": thesis,
            "optimized_content": "",
        }
        final_state = self._workflow.invoke(initial_state)
        return final_state.get("optimized_content", "錯誤：無法生成優化後的內容。")

    def _run_optimizer(self, state: OptimizeState) -> OptimizeState:
        """
        Node that runs the optimization process using an LLM.
        """
        self.logger.info("Executing optimization node")

        thesis: PydanticThesis = state["thesis"]

        llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )

        # Create the full prompt chain
        prompt_chain = ChatPromptTemplate.from_messages(
            [
                ("system", self._optimization_rules),
                ("human", HUMAN_PROMPT_TEMPLATE),
            ]
        )

        self.logger.info("Sending content to LLM for optimization")
        try:
            chain = prompt_chain | llm
            response = chain.invoke(
                {
                    "thesis_title": thesis.title,
                    "thesis_keywords": (
                        ", ".join([keyword.name for keyword in thesis.keywords])
                        if thesis.keywords
                        else "無關鍵字"
                    ),
                    "thesis_content": thesis.content,
                }
            )
            optimized_content = (
                response.content if hasattr(response, "content") else str(response)
            )
            state["optimized_content"] = optimized_content
            self.logger.info("Thesis optimization completed successfully")
        except Exception as e:
            self.logger.error(f"Error during LLM optimization: {str(e)}")
            state["optimized_content"] = f"Error during optimization: {str(e)}"

        return state


# --- Instance and Tool Definition ---

optimize_instance = Optimize()


@tool(
    description=TOOL_PROMPT,
)
def optimize_thesis_tool(state: Annotated[ChatbotState, InjectedState]) -> str:
    """Optimize thesis content and provide a report."""
    thesis = state.get("thesis")
    if not thesis:
        return "錯誤：找不到可用的論文進行優化。"

    if not thesis.content or thesis.content.strip() == "":
        return "錯誤：論文內容為空，無法進行優化。"

    try:
        # Use the class instance to run the workflow
        optimization_report = optimize_instance.run(thesis)
        return optimization_report
    except Exception as e:
        return f"優化過程中發生錯誤：{str(e)}"

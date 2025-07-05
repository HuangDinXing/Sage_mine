from uuid import UUID

from fastapi import HTTPException
from langchain.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from models.base import Thesis as PydanticThesis
from repositories.thesis_repository import ThesisRepository
from services.base_service import BaseService

# 讀取優化規則
OPTIMIZE_RULES_PATH = "/app/prompts/optimize-thesis.md"

SYSTEM_TEMPLATE = """
# 學術論文優化專家

你是一位經驗豐富的學術寫作顧問 AI，專門協助研究生優化學術論文。你的任務是根據提供的論文優化規則，對論文內容進行全面且精準的改進。

## 優化流程

請按照以下步驟進行論文優化：

### 第一步：深度分析
- 仔細閱讀論文內容，理解研究主題、方法論和核心貢獻
- 識別論文結構（摘要、引言、方法、實驗、結論等）
- 分析邏輯流程和論證結構

### 第二步：規則對照
- 逐一檢查下方「論文優化規則」中的每個要點
- 識別需要改進的具體部分
- 標記不符合規範的格式或表達

### 第三步：格式保持
**重要：嚴格保持原有格式**
- ✅ 保持所有 Markdown 語法（#標題、**粗體**、*斜體*、列表等）
- ✅ 保持所有 LaTeX 公式語法（$inline$、$$display$$）
- ✅ 保持表格、圖片引用、代碼塊等格式
- ❌ 不要改變原有的結構層次
- ❌ 不要破壞數學公式的語法

### 第四步：內容優化
- 改進語言表達，使其更加學術化和專業化
- 完善邏輯連接，增強文章可讀性
- 根據規則補充必要的說明（如公式符號解釋）
- 優化參考文獻格式

### 第五步：品質檢查
- 確認所有優化規則都已應用
- 檢查格式是否完整保持
- 驗證內容邏輯是否清晰
- 確保研究觀點未被改變

## 優化規則
{rules}

## 注意事項
- **絕對禁止**：改變研究內容、數據、結論或學術觀點
- **必須保持**：原文的學術誠信和研究完整性
- **優化重點**：表達方式、格式規範、邏輯清晰度

## 輸出要求
請直接輸出優化後的完整論文內容，不需要額外的說明文字或分析報告。

---

## 論文基本資訊
**論文標題：** {thesis_title}
**關鍵字：** {thesis_keywords}
**待優化的論文內容：**
{thesis_content}
"""

OPTIMIZATION_STEPS_PROMPT = """
請按照系統提示中的五個步驟進行論文優化：
1. 深度分析論文結構和內容
2. 對照優化規則找出需要改進的地方
3. 嚴格保持原有的 Markdown + LaTeX 格式
4. 進行內容優化（語言表達、邏輯連接、格式規範）
5. 進行品質檢查確保所有規則都已應用
請直接輸出優化後的完整論文內容，不要包含任何額外的解釋或分析。
"""


class OptimizeState(dict):
    """State for the optimization workflow"""

    thesis: PydanticThesis
    optimized_content: str


class OptimizeService(BaseService):
    """Service for optimizing thesis content using AI."""

    def __init__(self):
        super().__init__()

        self.llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )

        # Load optimization rules
        self.optimization_rules = self._load_optimization_rules()

        self.prompt = ChatPromptTemplate.from_template(SYSTEM_TEMPLATE)

        # Build workflow
        workflow_builder = StateGraph(OptimizeState)

        workflow_builder.add_node("optimize", self.optimize)

        workflow_builder.add_edge(START, "optimize")
        workflow_builder.add_edge("optimize", END)

        self.workflow = workflow_builder.compile()

    def _load_optimization_rules(self) -> str:
        """Load optimization rules from markdown file."""
        try:
            with open(OPTIMIZE_RULES_PATH, "r", encoding="utf-8") as file:
                return file.read()
        except FileNotFoundError:
            print(
                f"Warning: Optimization rules file not found at {OPTIMIZE_RULES_PATH}"
            )
            return "使用一般的學術寫作優化原則。"

    async def optimize_thesis(
        self, thesis_id: UUID, user_id: UUID, db_session: AsyncSession
    ) -> str:
        """
        Optimize thesis content using AI.

        Args:
            thesis_id: UUID of the thesis to optimize
            user_id: UUID of the user (for authorization)
            db_session: Database session

        Returns:
            str: Optimized thesis content

        Raises:
            HTTPException: If thesis not found (404) or not owned by user (404)
        """
        try:
            # 獲取完整的 thesis 數據
            thesis = await self._fetch_thesis(thesis_id, user_id, db_session)

            if thesis.content.strip() == "":
                raise HTTPException(
                    status_code=400,
                    detail="Thesis content is empty or not provided.",
                )

            # 創建 workflow 的初始狀態
            initial_state: OptimizeState = {
                "thesis": thesis,
                "optimized_content": "",
            }

            # 執行 workflow
            final_state = await self.workflow.ainvoke(initial_state)
            return final_state.get(
                "optimized_content", "Error: Could not generate optimized content."
            )

        except HTTPException:
            # Re-raise HTTP exceptions (like 404)
            raise
        except Exception as e:
            print(f"Error during thesis optimization: {str(e)}")
            raise HTTPException(
                status_code=500, detail="Internal error during thesis optimization"
            )

    async def _fetch_thesis(
        self, thesis_id: UUID, user_id: UUID, db_session: AsyncSession
    ) -> PydanticThesis:
        """
        Fetch thesis data from database with user validation.

        Args:
            thesis_id: UUID of the thesis
            user_id: UUID of the user (for authorization)
            db_session: Database session

        Returns:
            Thesis: Thesis data

        Raises:
            HTTPException: If thesis not found or not accessible
        """
        print("--- Fetching Thesis Data ---")

        repo = ThesisRepository(db_session)
        db_thesis = await repo.get_by_id_and_user(thesis_id, user_id)

        if not db_thesis:
            raise HTTPException(
                status_code=404,
                detail=f"Thesis with ID {thesis_id} not found or not accessible",
            )

        # Convert to Pydantic model to access all data easily
        thesis = PydanticThesis.from_orm(db_thesis)

        print(f"--- Fetched thesis: {thesis.title} ---")

        return thesis

    def optimize(self, state: OptimizeState) -> OptimizeState:
        """Optimize thesis content using LLM."""
        print("--- Optimizing Thesis Content ---")

        thesis: PydanticThesis = state.get("thesis")

        # Prepare the system prompt with title and keywords
        system_prompt_message = self.prompt.invoke(
            {
                "rules": self.optimization_rules,
                "thesis_content": thesis.content,
                "thesis_title": thesis.title,
                "thesis_keywords": (
                    ", ".join([keyword.name for keyword in thesis.keywords])
                    if thesis.keywords
                    else "無關鍵字"
                ),
            }
        )

        # Create messages for LLM
        messages = [
            SystemMessage(content=system_prompt_message.to_string()),
            HumanMessage(content=OPTIMIZATION_STEPS_PROMPT),
        ]

        print("--- Sending content to LLM for optimization ---")

        try:
            response = self.llm.invoke(messages)
            optimized_content = (
                response.content if hasattr(response, "content") else str(response)
            )

            state["optimized_content"] = optimized_content
            print("--- Thesis optimization completed ---")

        except Exception as e:
            print(f"Error during LLM optimization: {str(e)}")
            state["optimized_content"] = f"Error during optimization: {str(e)}"

        return state

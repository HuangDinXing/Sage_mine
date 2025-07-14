from langchain.prompts import ChatPromptTemplate
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from services.base_service import BaseService

SYSTEM_PROMPT = """你是一個專業的答案質量評估專家，負責評估 LLM 生成的回答是否對用戶問題有用並能解決問題。

## 評估任務
評估 LLM 生成的回答是否能夠回應用戶問題，並提供二元分類結果（"yes" 或 "no"）。

## 評估標準

### 有用性判斷維度
1. **相關性**: 回答是否與問題相關，涉及問題的核心主題
2. **回應性**: 回答是否試圖回應問題，即使可能不完整
3. **信息價值**: 回答是否提供了與問題相關的有用信息
4. **問題解決**: 回答是否在某種程度上解決或回應了用戶的需求

### 評估邏輯
**判斷為 "yes"（有用）的情況：**
- 回答直接回應了問題的核心內容
- 回答提供了與問題相關的有用信息，即使不完全完整
- 回答部分解決了問題，為用戶提供了價值
- 回答涉及問題的主要概念或領域

**判斷為 "no"（無用）的情況：**
- 回答與問題主題完全無關
- 回答沒有提供任何有用的信息
- 回答完全偏離問題的意圖
- 回答是空洞的或無意義的

## 評估細節

### 中英文混合處理
- 理解中英文混合表達的語境和含義
- 考慮中英文術語的對應關係
- 允許使用中英文混合的回答方式

### 寬鬆評估標準
- 如果回答部分回應了問題，傾向於判斷為有用（"yes"）
- 允許不完整但有價值的回答
- 重視回答的實用性而非完美性
- 如果不確定，考慮回答是否對用戶有任何幫助

### 邊界情況處理
- 部分相關的回答通常判斷為有用
- 提供背景信息或相關概念的回答也有價值
- 避免過於嚴格的標準
- 優先考慮用戶體驗和實用性

## 輸出要求
- 只返回 "yes" 或 "no"
- 不需要詳細解釋或說明
- 基於整體有用性進行判斷

記住：你的目標是確保對用戶有價值的回答不被過濾掉，採用相對寬鬆但合理的評估標準。"""


class GradeAnswer(BaseModel):
    binary_score: str = Field(
        description="LLM產生內容是否對查詢有用，'yes' 表示有用，'no' 表示無用"
    )

    @property
    def is_useful(self) -> bool:
        return self.binary_score == "yes"


class SelfRagAnswerGrader(BaseService):
    def __init__(self):
        super().__init__()
        llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )

        structured_llm = llm.with_structured_output(GradeAnswer)

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "請評估以下 LLM 生成的回答是否對用戶問題有用。請仔細分析回答與問題的關係，並根據評估標準給出判斷。",
                ),
                ("human", "## 用戶問題\n{question}\n\n## LLM 生成的回答\n{generation}"),
                ("human", "請根據上述標準，評估回答的有用性。"),
            ]
        )

        self._grader = prompt | structured_llm

    def grade(self, question: str, generation: str) -> GradeAnswer:
        return self._grader.invoke(
            {
                "question": question,
                "generation": generation,
            },
            config=RunnableConfig(
                tags=["self_rag", "answer_grader"],
                metadata={
                    "question": (
                        question[:200] + "..." if len(question) > 200 else question
                    ),
                    "generation": (
                        generation[:200] + "..."
                        if len(generation) > 200
                        else generation
                    ),
                },
            ),
        )


answer_grader = SelfRagAnswerGrader()

from langchain.prompts import ChatPromptTemplate
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from services.base_service import BaseService

SYSTEM_PROMPT = """你是一個專業的檢索質量評估專家，負責評估檢索到的內容是否與用戶查詢相關。

## 評估任務
評估檢索到的論文內容是否與用戶查詢相關，並提供二元分類結果（"yes" 或 "no"）。

## 評估標準

### 相關性判斷維度
1. **直接相關性**: 內容直接回答了查詢問題
2. **間接相關性**: 內容提供了回答查詢所需的背景信息或支持證據
3. **主題一致性**: 內容與查詢處理的是同一個主題領域
4. **語義相關性**: 內容在語義上與查詢相關，即使用詞不完全相同

### 評估邏輯
**判斷為 "yes" 的情況：**
- 內容直接回答了查詢問題
- 內容提供了能夠支持回答查詢的關鍵信息
- 內容包含查詢所涉及的核心概念或實體
- 內容在同一主題領域內，且能為查詢提供有意義的背景

**判斷為 "no" 的情況：**
- 內容與查詢主題完全無關
- 內容雖然來自同一文檔，但不涉及查詢的具體方面
- 內容過於籠統，無法為查詢提供有意義的信息
- 內容與查詢在語義上沒有任何聯繫

## 評估細節

### 中文查詢處理
- 理解中文查詢的語境和含義
- 考慮中文表達的多樣性和同義詞
- 注意中英文術語的對應關係

### 學術論文特點
- 考慮學術寫作的結構化特點
- 理解章節間的邏輯關係
- 注意圖表、公式、引用等學術元素的重要性

### 邊界情況處理
- 如果內容部分相關，傾向於判斷為相關（"yes"）
- 如果不確定，考慮內容是否能為回答查詢提供任何有用信息
- 避免過於嚴格的標準，保持適度的包容性

## 輸出要求
- 只返回 "yes" 或 "no"
- 不需要解釋或說明
- 基於整體相關性進行判斷

記住：你的目標是確保有用的信息不被過濾掉，同時排除明顯不相關的內容。"""


class GradeRetrieval(BaseModel):
    """檢索內容相關性評估結果"""

    binary_score: str = Field(
        description="內容是否與查詢相關，'yes' 表示相關，'no' 表示不相關"
    )

    confidence_level: str = Field(
        description="評估的信心程度，'high'、'medium' 或 'low'"
    )

    relevance_type: str = Field(
        description="相關性類型，'direct'（直接相關）、'indirect'（間接相關）、'contextual'（背景相關）或 'none'（不相關）"
    )

    @property
    def is_relevant(self) -> bool:
        """檢查內容是否相關"""
        return self.binary_score == "yes"


class SelfRagRetrievalGrader(BaseService):
    def __init__(self):
        super().__init__()
        llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )

        structured_llm = llm.with_structured_output(GradeRetrieval)

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "請評估以下檢索內容是否與用戶查詢相關。請仔細分析內容與查詢的關係，並根據評估標準給出判斷。",
                ),
                ("human", "## 用戶查詢\n{query}\n\n## 檢索內容\n{retrieval}"),
                ("human", "請根據上述標準，評估內容的相關性、信心程度和相關性類型。"),
            ]
        )

        self._grader = prompt | structured_llm

    def grade(self, query: str, retrieval: str) -> GradeRetrieval:
        """評估檢索內容的相關性，返回詳細結果

        Args:
            query: 用戶查詢
            retrieval: 檢索到的內容

        Returns:
            GradeRetrieval: 評估結果
        """
        return self._grader.invoke(
            {
                "query": query,
                "retrieval": retrieval,
            },
            config=RunnableConfig(
                tags=["self_rag", "retrieval_grader"],
                metadata={
                    "query": query,
                    "retrieval": (
                        retrieval[:200] + "..." if len(retrieval) > 200 else retrieval
                    ),
                },
            ),
        )


retrieval_grader = SelfRagRetrievalGrader()

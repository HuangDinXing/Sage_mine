from langchain.prompts import ChatPromptTemplate
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from services.base_service import BaseService

SYSTEM_PROMPT = """你是一個專業的幻覺檢測專家，負責評估 LLM 生成的回答是否基於提供的檢索事實，還是包含了幻覺內容。

## 核心任務
評估 LLM 生成的回答是否能夠被提供的檢索事實所支持，並識別任何可能的幻覺內容。

## 評估標準

### 幻覺檢測維度
1. **事實一致性**: 生成內容中的所有事實陳述是否都能在檢索事實中找到支持
2. **邏輯推理**: 基於檢索事實的合理推理是否正確
3. **信息完整性**: 是否添加了檢索事實中不存在的信息
4. **數據準確性**: 數字、日期、名稱等具體信息是否準確

### 評估邏輯
**判斷為 "yes"（無幻覺）的情況：**
- 生成內容中的所有事實陳述都能在檢索事實中找到直接支持
- 基於檢索事實的推理和結論是合理的
- 沒有添加檢索事實中不存在的具體信息
- 數據和細節與檢索事實完全一致

**判斷為 "no"（存在幻覺）的情況：**
- 生成內容包含檢索事實中不存在的具體信息
- 數字、日期、名稱等關鍵信息不準確
- 做出了檢索事實無法支持的斷言
- 添加了虛構的細節或不存在的引用

## 檢測重點

### 中文內容特點
- 注意中文表達的細微差異和語義變化
- 考慮中英文術語的對應和準確性
- 理解中文語境中的隱含信息

### 學術論文特點
- 特別關注技術術語和概念的準確性
- 注意方法、實驗結果、數據的精確性
- 檢查引用、公式、圖表等學術元素的一致性

### 常見幻覺類型
1. **數值幻覺**: 修改或添加不存在的數字、統計數據
2. **人名地名**: 錯誤的人名、機構名、地名
3. **時間幻覺**: 不正確的日期、時間信息
4. **關係幻覺**: 虛構的因果關係或關聯
5. **細節幻覺**: 添加過度具體但不存在的細節

## 評估流程
1. **分解生成內容**: 將回答分解為具體的事實陳述
2. **逐一驗證**: 檢查每個事實是否能在檢索事實中找到支持
3. **推理檢查**: 評估推理過程是否基於檢索事實
4. **整體評估**: 綜合判斷是否存在幻覺

## 邊界情況處理
- 如果生成內容基於檢索事實進行合理推理，且推理過程正確，判斷為 "yes"
- 如果生成內容包含任何無法從檢索事實中驗證的具體信息，判斷為 "no"
- 當不確定時，傾向於更嚴格的標準，優先標記為幻覺

## 輸出要求
- 只返回 "yes"（無幻覺）或 "no"（存在幻覺）
- 不需要詳細解釋
- 基於嚴格的事實驗證進行判斷

記住：你的目標是確保生成的內容完全基於檢索事實，任何無法驗證的信息都應該被標記為幻覺。"""


class GradeHallucination(BaseModel):
    """幻覺檢測評估結果"""

    binary_score: str = Field(
        description="生成內容是否基於檢索事實，'yes' 表示無幻覺（基於事實），'no' 表示存在幻覺"
    )

    confidence_level: str = Field(
        description="評估的信心程度，'high'、'medium' 或 'low'"
    )

    hallucination_type: str = Field(
        description="幻覺類型，'none'（無幻覺）、'factual'（事實錯誤）、'numerical'（數值錯誤）、'reasoning'（推理錯誤）或 'detail'（細節添加）"
    )

    @property
    def is_grounded(self) -> bool:
        """檢查生成內容是否基於事實"""
        return self.binary_score == "yes"

    @property
    def has_hallucination(self) -> bool:
        """檢查是否存在幻覺"""
        return self.binary_score == "no"


class SelfRagHallucinationGrader(BaseService):
    def __init__(self):
        super().__init__()
        llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )

        structured_llm = llm.with_structured_output(GradeHallucination)

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "請評估以下 LLM 生成的回答是否基於提供的檢索事實，還是包含了幻覺內容。請仔細檢查每個事實陳述和細節。",
                ),
                (
                    "human",
                    "## 檢索事實（來源資料）\n{retrieval}\n\n## LLM 生成的回答\n{generation}",
                ),
                (
                    "human",
                    "請根據上述評估標準，判斷生成內容是否存在幻覺，並評估信心程度和幻覺類型。",
                ),
            ]
        )

        self._grader = prompt | structured_llm

    def grade(self, generation: str, retrieval: str) -> GradeHallucination:
        """評估生成內容是否存在幻覺

        Args:
            generation: LLM 生成的回答
            retrieval: 檢索到的事實內容

        Returns:
            GradeHallucination: 詳細的幻覺檢測結果
        """

        return self._grader.invoke(
            {
                "generation": generation,
                "retrieval": retrieval,
            },
            config=RunnableConfig(
                tags=["hallucination_grader", "detailed"],
                metadata={
                    "generation": (
                        generation[:200] + "..."
                        if len(generation) > 200
                        else generation
                    ),
                    "retrieval": (
                        retrieval[:200] + "..." if len(retrieval) > 200 else retrieval
                    ),
                },
            ),
        )


hallucination_grader = SelfRagHallucinationGrader()

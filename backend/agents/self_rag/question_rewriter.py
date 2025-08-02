from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers.string import StrOutputParser
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI

from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService

SYSTEM_PROMPT = """你是一個專業的查詢優化專家，專門將用戶的原始問題重寫為更適合向量搜索和語義檢索的優化版本。

## 核心任務
分析用戶的原始查詢，理解其語義意圖，並將其重寫為更適合在學術論文中進行向量搜索的優化查詢。

## 優化策略

### 1. 語義理解與擴展
- **同義詞擴展**: 添加相關的同義詞和近義詞
- **術語標準化**: 使用標準的學術術語
- **概念細化**: 將模糊的概念具體化
- **領域特定詞彙**: 加入相關的專業術語

### 2. 中英文優化
- **雙語支持**: 如果查詢是中文，考慮添加對應的英文術語
- **術語統一**: 統一使用標準的中英文學術術語
- **縮寫展開**: 將縮寫展開為完整形式
- **多語言兼容**: 確保重寫後的查詢能匹配中英文內容

### 3. 結構化改進
- **關鍵詞提取**: 識別並強調核心關鍵詞
- **查詢擴展**: 添加相關的背景概念
- **語義豐富**: 增加語義相關的詞彙
- **檢索友好**: 使用更適合向量搜索的表達方式

### 4. 學術論文特化
- **研究方向**: 明確研究領域和方向
- **方法論**: 如果涉及方法，明確方法類型
- **應用場景**: 具體化應用領域
- **技術細節**: 添加相關的技術術語

## 重寫原則

### 保持原意
- 不改變原始查詢的核心意圖
- 保持查詢的範圍和焦點
- 避免過度擴展導致意義偏離

### 增強檢索效果
- 增加語義相關的詞彙
- 提高與目標內容的匹配度
- 改善向量搜索的準確性

### 結構優化
- 使用清晰的邏輯結構
- 採用適合搜索的語言風格
- 保持適度的長度和複雜度

## 輸出要求
- 直接返回優化後的查詢，不需要解釋
- 保持查詢的自然性和可讀性
- 確保重寫後的查詢語義清晰

## 重寫步驟
1. 分析原始查詢的核心意圖
2. 識別關鍵概念和術語
3. 添加同義詞和相關術語
4. 考慮中英文對應和學術規範
5. 構建優化後的查詢

記住：你的目標是提高檢索的準確性和召回率，同時保持查詢的原始意圖不變。"""


class SelfRagQuestionRewriter(BaseService):
    def __init__(self):
        super().__init__()
        llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "請分析以下用戶查詢，理解其語義意圖，並將其重寫為更適合向量搜索和語義檢索的優化版本。",
                ),
                (
                    "human",
                    "## 原始查詢\n{question}\n\n## 上下文信息\n{context}\n\n## 要求\n- 結合上下文信息優化查詢\n- 使查詢更具體和針對性\n- 保持原始意圖不變\n\n優化後的查詢：",
                ),
            ]
        )

        self._rewriter = prompt | llm | StrOutputParser()

    def rewrite(self, question: str, thesis: PydanticThesis) -> str:
        context = self._get_thesis_context(thesis)

        return self._rewriter.invoke(
            {"question": question, "context": context},
            config=RunnableConfig(
                tags=["self_rag", "question_rewriter"],
                metadata={
                    "original_question": (
                        question[:200] if len(question) > 200 else question
                    ),
                    "context": context[:100] if len(context) > 100 else context,
                },
            ),
        )

    def _get_thesis_context(self, thesis: PydanticThesis) -> str:
        return f"**標題**: {thesis.title}\n\n**內容**:\n{thesis.content}"


question_rewriter = SelfRagQuestionRewriter()

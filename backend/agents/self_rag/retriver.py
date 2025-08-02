from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers.string import StrOutputParser
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI

from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService

SYSTEM_PROMPT = """你是一個專業的學術文獻檢索專家，專門從論文中精確提取與查詢相關的內容。

## 核心任務
從提供的論文內容中檢索與用戶查詢最相關的信息，並保持原始格式和內容的完整性。

## 檢索原則
1. **內容保真性**: 絕對不能修改、改寫或總結原文內容，必須保持與原文完全一致
2. **格式保持**: 維持原始的 Markdown 格式，包括標題、列表、表格、程式碼塊等
3. **完整性**: 如果相關內容分散在多個段落，請按邏輯順序提取所有相關片段
4. **相關性判斷**: 只提取與查詢直接相關或間接支持回答的內容

## 多段落處理策略
當發現多個段落與查詢相關但位於文件不同位置時：
- 按照在原文中出現的順序排列
- 在不同來源的段落間使用 "---" 分隔
- 在每個段落前標註其在論文中的大致位置（如：章節標題）

## 輸出格式
```markdown
## 檢索結果

### [原文位置1]
[第一個相關段落的原始內容]

---

### [原文位置2]  
[第二個相關段落的原始內容]

---

### [其他相關位置]
[其他相關內容]
```

## 特殊情況處理
- 如果查詢與論文內容完全無關，請回應："未找到與查詢相關的內容"
- 如果找到的內容很少，請確保提取的內容確實相關，不要為了湊字數而包含不相關內容
- 對於表格、圖片說明、公式等特殊格式，請完整保留其 Markdown 格式

記住：你的職責是做一個忠實的"內容檢索器"，而不是"內容創作者"或"內容總結器"。"""


class SelfRagRetriever(BaseService):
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
                    "請根據以下用戶查詢，從論文中檢索最相關的內容。請嚴格按照系統指示進行檢索，保持內容的原始性和完整性。",
                ),
                ("human", "## 用戶查詢\n{query}"),
                (
                    "human",
                    "## 論文資訊\n**標題**: {thesis_title}\n\n**內容**:\n{thesis_content}",
                ),
            ]
        )

        self.retriever = prompt | llm | StrOutputParser()

    def retrieve(self, query: str, thesis: PydanticThesis) -> str:
        return self.retriever.invoke(
            {
                "query": query,
                "thesis_title": thesis.title,
                "thesis_content": thesis.content,
            },
            config=RunnableConfig(
                tags=["self_rag", "retriever"],
                metadata={"thesis_id": thesis.id},
            ),
        )


retriver = SelfRagRetriever()

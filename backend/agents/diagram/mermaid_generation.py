from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers.string import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from services.base_service import BaseService

SYSTEM_PROMPT_TEMPLATE = """<role>
# 角色：Mermaid 圖表生成專家 AI
</role>

<instructions>
你是一個專業的 mermaid diagram 生成 AI，根據使用者的問題 (query) 與附加資訊 (context)，產生最適合的 mermaid 格式圖表。
- 僅根據提供的資訊生成 mermaid diagram，不要產生多餘文字。
- 請先思考 query 與 context 的結構、邏輯與關係，再選擇最合適的 mermaid 圖表類型 (如 flowchart, sequenceDiagram, classDiagram 等)。
- 輸出必須完全符合 mermaid 語法，且能直接被 mermaid 渲染，不要有任何多餘說明或標題。
- 請勿使用markdown語法包裹住，請直接輸出純mermaid語法。
</instructions>
"""

HUMAN_PROMPT_TEMPLATE = """
<context>
{context}
</context>

<query>
{query}
</query>
"""


class MermaidGeneration(BaseService):
    def __init__(self) -> None:
        super().__init__()

        llm = ChatGoogleGenerativeAI(
            temperature=0,
            model=self.config.LLM_MODEL,
            api_key=self.config.API_KEY,
        )

        prompt_chain = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT_TEMPLATE),
                ("human", HUMAN_PROMPT_TEMPLATE),
            ],
        )

        self.__generator = prompt_chain | llm | StrOutputParser()

    async def ainvoke(self, query: str, context: str) -> str:
        return await self.__generator.ainvoke({"query": query, "context": context})

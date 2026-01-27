from typing import cast

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables.config import RunnableConfig
from pydantic import BaseModel, Field

from agents.common.providers.factory import ModelFactory
from models.provider.provider import ProviderConfig
from models.thesis.author import Author
from models.thesis.keyword import Keyword
from models.thesis.reference import Reference

# Constants
CONTENT_PREVIEW_LENGTH = 200


class ThesisExtraction(BaseModel):
    title: str = Field(
        ...,
        description="論文的完整標題,從文檔開頭的一級標題(# 標題)中提取。移除 markdown 標記符號,保持原文語言,去除前後空白。如有多個一級標題,選擇最能代表論文主題的標題。範例:'人工智慧在醫療診斷中的應用研究'、'Deep Learning for Medical Image Analysis'",
    )
    authors: list[Author] = Field(
        default_factory=list,
        description="論文作者列表,從標題下方的作者行、'作者'、'Author(s)'、'By' 等關鍵字後提取。多個作者用逗號、分號或換行分隔,提取姓名和電子郵件(如果有),移除職稱、機構信息。如果文件中沒有明確的作者信息,可以為空列表",
    )
    keywords: list[Keyword] = Field(
        default_factory=list,
        description="論文關鍵字列表,從 '關鍵字'、'Keywords'、'關鍵詞' 後的內容或摘要附近提取。用逗號、分號分隔,每個關鍵字去除前後空白,保持原文語言,避免過於泛泛的詞語。如果文件中沒有明確標註關鍵字,可以為空列表",
    )
    references: list[Reference] = Field(
        default_factory=list,
        description="論文參考文獻列表,從 '參考文獻'、'References'、'Bibliography' 章節或文檔末尾的引用列表中提取。根據格式特徵智能判斷文獻類型,從標題生成簡化的 cite_key,處理各種引用格式(APA, IEEE, Chicago等)。如果文件中沒有參考文獻部分,可以為空列表",
    )


SYSTEM_PROMPT = """你是一個專業的學術論文資料提取專家,專門負責從 markdown 內容中提取結構化資料。

## 核心任務
將 markdown 格式的論文內容精確地結構化提取到 ThesisExtraction 模型中,每個欄位都有詳細的提取指導說明。

## 提取原則

### 資料分離原則
- **title**: 提取論文主標題
- **authors**: 提取作者信息列表
- **keywords**: 提取關鍵字列表
- **references**: 提取參考文獻列表
- **content**: 僅存放上述欄位以外的剩餘內容

### 內容處理規則
1. **內容分離**: 已提取到專門欄位的資料不重複存在 content 中
2. **學術嚴謹**: 不修改、不推測、不添加原文沒有的信息

### 特殊情況處理
- 當某些信息不可用時,使用空值或空列表

## 輸出要求
嚴格按照 ThesisExtraction 模型結構輸出,確保資料的原始性和準確性。"""


class DataExtractor:
    def __init__(self) -> None:
        self._prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                ("human", "內容如下：\n\n{content}"),
            ],
        )

    async def extract(
        self,
        content: str,
        provider_config: ProviderConfig,
    ) -> ThesisExtraction:
        if provider_config is None:
            msg = "Provider config is required for data extraction"
            raise ValueError(msg)

        model = ModelFactory.create_chat_model(config=provider_config)

        structured_llm = model.with_structured_output(ThesisExtraction)
        extractor = self._prompt | structured_llm

        result = await extractor.ainvoke(
            {
                "content": content,
            },
            config=RunnableConfig(
                tags=["thesis_extractor", "data_extractor"],
                metadata={
                    "content_length": len(content),
                    "content_preview": (
                        content[:CONTENT_PREVIEW_LENGTH] + "..."
                        if len(content) > CONTENT_PREVIEW_LENGTH
                        else content
                    ),
                },
            ),
        )
        return cast("ThesisExtraction", result)

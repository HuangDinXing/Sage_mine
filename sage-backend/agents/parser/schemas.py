from enum import Enum

from pydantic import BaseModel, Field

from schemas.thesis.author import Author
from schemas.thesis.keyword import Keyword
from schemas.thesis.reference import Reference


class ThesisExtraction(BaseModel):
    title: str = Field(
        ...,
        description="論文的完整標題,從文檔開頭的一級標題(# 標題)中提取。移除 markdown 標記符號,保持原文語言,去除前後空白。如有多個一級標題,選擇最能代表論文主題的標題。範例:'人工智慧在醫療診斷中的應用研究'、'Deep Learning for Medical Image Analysis'",
    )
    abstract: str = Field(
        default="",
        description="論文摘要,從「摘要」「Abstract」等區域提取完整的摘要內容。如果沒有摘要,返回空字串",
    )
    acknowledgement: str = Field(
        default="",
        description="論文誌謝內容,從「誌謝」「Acknowledgements」「致謝」等區域提取完整內容,保持原文語言。如果沒有誌謝,返回空字串",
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


class MetadataExtraction(BaseModel):
    """Extraction result for front matter (title, authors, abstract, keywords)."""

    title: str = Field(
        ...,
        description="論文的完整標題,移除 markdown 標記符號,保持原文語言,去除前後空白。如有多個一級標題,選擇最能代表論文主題的標題",
    )
    abstract: str = Field(
        "",
        description="論文摘要,從「摘要」「Abstract」等區域提取完整的摘要內容。如果沒有摘要,返回空字串",
    )
    authors: list[Author] = Field(
        default_factory=list,
        description="論文作者列表,提取姓名和電子郵件(如果有),移除職稱、機構信息。多個作者用逗號、分號或換行分隔。如果沒有明確的作者信息,可以為空列表",
    )
    keywords: list[Keyword] = Field(
        default_factory=list,
        description="論文關鍵字列表,從「關鍵字」「Keywords」「關鍵詞」後的內容提取。用逗號、分號分隔,每個關鍵字去除前後空白,保持原文語言。如果沒有明確標註關鍵字,可以為空列表",
    )


class ReferencesExtraction(BaseModel):
    """Extraction result for the references section."""

    references: list[Reference] = Field(
        default_factory=list,
        description="論文參考文獻列表,根據格式特徵智能判斷文獻類型(article, book, inproceedings 等),從標題生成簡化的 cite_key,處理各種引用格式(APA, IEEE, Chicago 等)。如果沒有參考文獻,可以為空列表",
    )


class SectionTag(str, Enum):
    METADATA = "metadata"
    REFERENCES = "references"
    BODY = "body"
    ACKNOWLEDGEMENT = "acknowledgement"
    OTHER = "other"


class ClassifiedSection(BaseModel):
    """Single section classification result from LLM."""

    index: int = Field(description="章節索引（從 0 開始）")
    tag: SectionTag = Field(description="章節分類標籤")


class SectionClassification(BaseModel):
    """LLM batch classification result for all sections."""

    classifications: list[ClassifiedSection] = Field(
        description="每個章節的分類結果",
    )

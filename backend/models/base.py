from datetime import datetime
from typing import List

from langchain_core.documents import Document
from pydantic import BaseModel, Field
from typing_extensions import List, TypedDict


class Query(BaseModel):
    """查詢請求模型

    這個模型用於處理用戶發送到RAG系統的查詢請求。

    屬性:
        text (str): 用戶的查詢文本，例如："請問論文的研究方法是什麼？"
    """

    text: str = Field(..., description="用戶的查詢文本")


class Response(BaseModel):
    """回應模型

    這個模型用於構建RAG系統的回應。

    屬性:
        answer (str): AI生成的回答內容
    """

    answer: str = Field(..., description="AI生成的回答內容")


class DocumentMetadata(BaseModel):
    """文件元數據模型"""

    id: str
    filename: str


class State(TypedDict):
    question: str
    context: List[Document]
    answer: str

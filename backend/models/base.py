from typing import Optional

from fastapi import UploadFile
from langgraph.graph import MessagesState
from pydantic import BaseModel, Field


class Query(BaseModel):
    text: str = Field(...)
    user_id: str = Field(...)
    file: Optional[UploadFile] = Field(None)


class Response(BaseModel):
    answer: str = Field(...)


class DocumentMetadata(BaseModel):
    id: str
    filename: str


class QueryState(MessagesState):
    file_context: Optional[str] = None

from pydantic import BaseModel, Field


class ParagraphStyle(BaseModel):
    text: str = Field(..., description="段落文字預覽(最多20字, 超過則截斷為'...')")
    font_summary: list[str] = Field(
        default_factory=list,
        description="段落中使用的字體名稱列表 (格式: '字體名稱 (字體大小pt)')",
    )
    page_number: int = Field(..., ge=1, description="段落所在的頁碼(1-based)")


class ThesisStyle(BaseModel):
    paragraphs: list[ParagraphStyle] = Field(
        default_factory=list,
        description="文件中所有段落的讀取結果",
    )

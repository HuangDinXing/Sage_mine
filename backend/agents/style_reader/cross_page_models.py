"""跨頁元素偵測的資料模型"""

from enum import Enum

from pydantic import BaseModel, Field


class ElementType(str, Enum):
    """元素類型"""

    IMAGE = "image"
    TABLE = "table"


class CrossPageElement(BaseModel):
    """跨頁元素資訊"""

    element_type: ElementType = Field(..., description="元素類型 (image/table)")
    start_page: int = Field(..., ge=1, description="起始頁碼 (1-based)")
    end_page: int = Field(..., ge=1, description="結束頁碼 (1-based)")
    bbox_start: tuple[float, float, float, float] = Field(
        ...,
        description="起始頁的邊界框 (x0, y0, x1, y1)",
    )
    bbox_end: tuple[float, float, float, float] = Field(
        ...,
        description="結束頁的邊界框 (x0, y0, x1, y1)",
    )
    description: str = Field(
        default="",
        description="元素描述 (如表格標題或圖片說明)",
    )


class ImageInfo(BaseModel):
    """單一圖片資訊"""

    page: int = Field(..., ge=1, description="圖片所在頁碼 (1-based)")
    bbox: tuple[float, float, float, float] = Field(
        ...,
        description="圖片邊界框 (x0, y0, x1, y1)",
    )
    xref: int = Field(..., description="圖片的 xref 引用")
    width: float = Field(..., description="圖片寬度")
    height: float = Field(..., description="圖片高度")


class TableInfo(BaseModel):
    """單一表格資訊"""

    page: int = Field(..., ge=1, description="表格所在頁碼 (1-based)")
    bbox: tuple[float, float, float, float] = Field(
        ...,
        description="表格邊界框 (x0, y0, x1, y1)",
    )
    col_count: int = Field(..., ge=1, description="表格欄位數量")
    row_count: int = Field(..., ge=1, description="表格列數")
    col_positions: list[float] = Field(
        default_factory=list,
        description="欄位的 x 座標位置列表",
    )


class CrossPageAnalysisResult(BaseModel):
    """跨頁分析結果"""

    cross_page_images: list[CrossPageElement] = Field(
        default_factory=list,
        description="跨頁圖片列表",
    )
    cross_page_tables: list[CrossPageElement] = Field(
        default_factory=list,
        description="跨頁表格列表",
    )
    total_images: int = Field(default=0, description="文件中的圖片總數")
    total_tables: int = Field(default=0, description="文件中的表格總數")
    cross_page_image_count: int = Field(default=0, description="跨頁圖片數量")
    cross_page_table_count: int = Field(default=0, description="跨頁表格數量")

    @property
    def has_cross_page_elements(self) -> bool:
        """是否存在跨頁元素"""
        return self.cross_page_image_count > 0 or self.cross_page_table_count > 0

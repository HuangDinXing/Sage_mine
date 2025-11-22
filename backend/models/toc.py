from pydantic import BaseModel, Field


class TocItem(BaseModel):
    level: int = Field(
        ...,
        ge=1,
        le=6,
        description="Heading level from 1 to 6",
    )
    text: str = Field(
        ...,
        min_length=1,
        description="The heading text content",
    )
    line_number: int = Field(
        ...,
        ge=1,
        description="Line number in the document (1-based)",
    )

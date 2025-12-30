"""Pydantic models for thesis analysis tasks."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnalysisTaskStatus(str, Enum):
    """Status of an analysis task."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisTaskResult(BaseModel):
    """Response model for analysis results."""

    model_config = ConfigDict(from_attributes=True)

    thesis_id: UUID = Field(..., description="The thesis ID")
    status: AnalysisTaskStatus = Field(
        ..., description="Current status of the analysis",
    )
    result: str | None = Field(None, description="Analysis result report")
    error_message: str | None = Field(None, description="Error message if failed")
    created_at: datetime = Field(..., description="When the task was created")
    updated_at: datetime = Field(..., description="When the task was last updated")

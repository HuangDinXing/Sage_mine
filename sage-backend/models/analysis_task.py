"""Pydantic models for thesis analysis tasks."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnalysisTaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisTask(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True,
        str_strip_whitespace=True,
    )

    thesis_id: UUID
    status: AnalysisTaskStatus = Field(default=AnalysisTaskStatus.PENDING)
    result: str | None = None
    error_message: str | None = None


class AnalysisTaskCreateData(BaseModel):
    thesis_id: UUID


class AnalysisTaskUpdateData(AnalysisTask):
    pass


class AnalysisTaskResult(AnalysisTask):
    created_at: datetime
    updated_at: datetime

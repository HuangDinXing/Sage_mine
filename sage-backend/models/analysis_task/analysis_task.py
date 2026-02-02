"""Pydantic models for thesis analysis tasks."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from models.analysis_task.thesis_mistake import ThesisMistake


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
    result: list[ThesisMistake] | None = None
    error_message: str | None = None

    @field_validator("result", mode="before")
    @classmethod
    def convert_result(
        cls,
        v: list[dict] | list[ThesisMistake] | None,
    ) -> list[ThesisMistake] | None:
        """Convert JSON dict to ThesisMistake objects if needed."""
        if v is None:
            return None
        if isinstance(v, list) and len(v) > 0 and isinstance(v[0], dict):
            return [ThesisMistake(**item) for item in v]
        return v


class AnalysisTaskCreateData(BaseModel):
    thesis_id: UUID


class AnalysisTaskUpdateData(AnalysisTask):
    pass


class AnalysisTaskResult(AnalysisTask):
    created_at: datetime
    updated_at: datetime

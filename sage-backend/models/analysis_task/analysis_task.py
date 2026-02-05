"""Pydantic models for thesis analysis tasks."""

from datetime import datetime
from enum import Enum
from typing import Any, cast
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
        v: list[dict[str, Any]] | list[ThesisMistake] | None,
    ) -> list[ThesisMistake] | None:
        if isinstance(v, list):
            if len(v) == 0:
                return []

            if isinstance(v[0], ThesisMistake):
                return cast("list[ThesisMistake]", v)

            if isinstance(v[0], dict):
                dict_list = cast("list[dict[str, Any]]", v)
                return [ThesisMistake(**item) for item in dict_list]

        return None


class AnalysisTaskCreateData(BaseModel):
    thesis_id: UUID


class AnalysisTaskUpdateData(AnalysisTask):
    pass


class AnalysisTaskResult(AnalysisTask):
    created_at: datetime
    updated_at: datetime

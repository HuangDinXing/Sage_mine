"""Pydantic models for thesis review tasks."""

from datetime import datetime
from enum import Enum
from typing import Any, cast
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from schemas.review_task.progress import ReviewProgress
from schemas.review_task.review_issue import ReviewIssue
from schemas.review_task.usage import ReviewUsage


class ReviewTaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    STOPPED = "stopped"

    @property
    def display_message(self) -> str:
        return _STATUS_MESSAGES.get(self, "未知狀態")


_STATUS_MESSAGES: dict[ReviewTaskStatus, str] = {
    ReviewTaskStatus.PENDING: "分析待執行",
    ReviewTaskStatus.PROCESSING: "分析進行中",
    ReviewTaskStatus.COMPLETED: "分析完成",
    ReviewTaskStatus.FAILED: "分析失敗",
    ReviewTaskStatus.PAUSED: "分析已暫停",
    ReviewTaskStatus.STOPPED: "分析已停止",
}


class ReviewTask(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True,
        str_strip_whitespace=True,
    )

    thesis_id: UUID
    status: ReviewTaskStatus = Field(default=ReviewTaskStatus.PENDING)
    result: list[ReviewIssue] | None = None
    error_message: str | None = None
    usage: ReviewUsage | None = None
    progress: ReviewProgress | None = None

    @field_validator("result", mode="before")
    @classmethod
    def convert_result(
        cls,
        v: list[dict[str, Any]] | list[ReviewIssue] | None,
    ) -> list[ReviewIssue] | None:
        if isinstance(v, list):
            if len(v) == 0:
                return []

            if isinstance(v[0], ReviewIssue):
                return cast("list[ReviewIssue]", v)

            if isinstance(v[0], dict):
                dict_list = cast("list[dict[str, Any]]", v)
                return [ReviewIssue(**item) for item in dict_list]

        return None


class ReviewTaskCreateData(BaseModel):
    thesis_id: UUID


class ReviewTaskUpdateData(ReviewTask):
    pass


class ReviewTaskResult(ReviewTask):
    created_at: datetime
    updated_at: datetime

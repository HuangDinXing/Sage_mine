"""通用基礎 models."""

from __future__ import annotations

from typing import TypeVar

from pydantic import BaseModel, Field

DataT = TypeVar("DataT")


class APIResponse[DataT](BaseModel):
    message: str = Field(..., description="Response message")
    data: DataT | None = Field(None, description="Response data")

    @classmethod
    def success(
        cls,
        message: str = "Success",
        data: DataT | None = None,
    ) -> APIResponse[DataT]:
        return cls(message=message, data=data)

    @classmethod
    def error(
        cls,
        message: str = "Error",
        data: DataT | None = None,
    ) -> APIResponse[DataT]:
        return cls(message=message, data=data)

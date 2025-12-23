from __future__ import annotations

from pydantic import BaseModel


class Rule(BaseModel):
    name: str
    description: str
    additional: str | None = None

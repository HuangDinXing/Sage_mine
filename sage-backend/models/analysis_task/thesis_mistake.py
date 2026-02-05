"""Pydantic model for thesis mistakes."""

from pydantic import BaseModel


class ThesisMistake(BaseModel):
    rule_type: str
    location: str
    explanation: str
    suggestion: str

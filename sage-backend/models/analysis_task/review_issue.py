"""Pydantic model for review issues."""

from pydantic import BaseModel


class ReviewIssue(BaseModel):
    rule_type: str
    location: str
    explanation: str
    suggestion: str

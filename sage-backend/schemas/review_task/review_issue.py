"""Pydantic model for review issues."""

from pydantic import BaseModel, Field


class ReviewIssueLLM(BaseModel):
    """LLM response format — excludes rule_type to save tokens."""

    location: str = Field(
        title="Issue location",
        description="The full chapter/section where the issue was found.",
    )
    explanation: str = Field(
        title="Explanation",
        description="Detailed explanation of why this violates the rule.",
    )
    suggestion: str = Field(
        title="Suggestion",
        description="Suggested fix for the author.",
    )


class ReviewIssue(ReviewIssueLLM):
    rule_type: str = Field(
        title="Rule type",
        description="The rule that was violated.",
    )

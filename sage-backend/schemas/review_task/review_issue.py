"""Pydantic model for review issues."""

from pydantic import BaseModel, Field


class ReviewIssueLLM(BaseModel):
    """LLM response format — excludes rule_type to save tokens."""

    location: str = Field(
        title="Issue location",
        description=(
            "Semantic path to where the violation occurs "
            "(e.g., 第三章 > 第 3.2 節 > 圖 3-1). Never a bare line number."
        ),
    )
    explanation: str = Field(
        title="Explanation",
        description=(
            "The exact text or element that violates the rule, plus one sentence "
            "stating how it violates. No hedging words (may, possibly, likely), "
            "no background, no generalization."
        ),
    )
    suggestion: str = Field(
        title="Suggestion",
        description="Concrete fix phrased as an imperative.",
    )


class ReviewIssue(ReviewIssueLLM):
    rule_type: str = Field(
        title="Rule type",
        description="The rule that was violated.",
    )

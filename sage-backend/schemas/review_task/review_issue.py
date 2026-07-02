"""Pydantic model for review issues."""

from typing import Literal

from pydantic import BaseModel, Field


class ReviewIssueLLM(BaseModel):
    """LLM response format — excludes rule_type to save tokens."""

    location: str = Field(
        title="Issue location",
        description="Semantic path to the violation, broadest to narrowest.",
    )
    explanation: str = Field(
        title="Explanation",
        description="The exact violating text or element, plus one sentence on how it violates.",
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
    # "pure_llm" / "liang_adapted_baseline" are no longer produced by new runs
    # but remain valid so historical rows still deserialize.
    source: Literal["agent", "agent_exp", "pure_llm", "liang_adapted_baseline"] = Field(
        default="agent",
        title="Source",
        description="The reviewer that produced this issue.",
    )

"""Token usage and cost summary for a review task.

Follows LangSmith's cost-tracking model: token counts are collected per
model from `usage_metadata`, priced against a model price map, and
aggregated to the task (trace) level. Costs are estimates in USD; None
means at least one involved model has no pricing entry.
"""

from pydantic import BaseModel, Field


class ModelUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cost_usd: float | None = None


class ReviewUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    total_cost_usd: float | None = None
    by_model: dict[str, ModelUsage] = Field(default_factory=dict)


def _add_costs(a: float | None, b: float | None) -> float | None:
    if a is None or b is None:
        return None
    return round(a + b, 6)


def merge_review_usage(
    base: ReviewUsage | None,
    new: ReviewUsage,
) -> ReviewUsage:
    """Accumulate usage across runs (a resumed review adds to its baseline)."""
    if base is None:
        return new

    by_model = {name: usage.model_copy() for name, usage in base.by_model.items()}
    for name, usage in new.by_model.items():
        existing = by_model.get(name)
        if existing is None:
            by_model[name] = usage.model_copy()
            continue
        by_model[name] = ModelUsage(
            input_tokens=existing.input_tokens + usage.input_tokens,
            output_tokens=existing.output_tokens + usage.output_tokens,
            cache_read_tokens=existing.cache_read_tokens + usage.cache_read_tokens,
            cost_usd=_add_costs(existing.cost_usd, usage.cost_usd),
        )

    return ReviewUsage(
        input_tokens=base.input_tokens + new.input_tokens,
        output_tokens=base.output_tokens + new.output_tokens,
        total_cost_usd=_add_costs(base.total_cost_usd, new.total_cost_usd),
        by_model=by_model,
    )

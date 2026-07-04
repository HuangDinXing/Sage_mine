"""Model price map for usage cost estimation.

Mirrors LangSmith's cost tracking: per-call `usage_metadata` is aggregated
per model, matched against a vendored price map (`model_pricing.json`,
same pattern semantics as the capability registry), and priced per token
type — cache reads are billed at the cached-input rate when known.
"""

from __future__ import annotations

import json
from fnmatch import fnmatch
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from schemas.review_task.usage import ModelUsage, ReviewUsage

if TYPE_CHECKING:
    from collections.abc import Mapping

    from schemas.provider.provider import LLMProvider

_REGISTRY_PATH = Path(__file__).parent / "model_pricing.json"

_TOKENS_PER_UNIT = 1_000_000


class ModelPricing(BaseModel):
    """USD per 1M tokens; cached_input None = charge cache reads as input."""

    input: float
    cached_input: float | None = None
    output: float


class _PricingRule(BaseModel):
    match: list[str]
    input: float
    cached_input: float | None = None
    output: float


class _ProviderPricing(BaseModel):
    models: list[_PricingRule] = Field(default_factory=list)


@lru_cache(maxsize=1)
def _load_registry() -> dict[str, _ProviderPricing]:
    raw = json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))
    return {
        provider: _ProviderPricing.model_validate(rules)
        for provider, rules in raw.items()
        if not provider.startswith("_")
    }


def _normalize(model_name: str) -> str:
    return model_name.removeprefix("models/").lower()


def resolve_pricing(
    provider: LLMProvider,
    model_name: str,
) -> ModelPricing | None:
    """Look up pricing for a model; None if unknown. First match wins."""
    rules = _load_registry().get(provider.value)
    if rules is None:
        return None

    name = _normalize(model_name)
    for rule in rules.models:
        if any(fnmatch(name, pattern) for pattern in rule.match):
            return ModelPricing(
                input=rule.input,
                cached_input=rule.cached_input,
                output=rule.output,
            )
    return None


def _model_usage(
    provider: LLMProvider | None,
    model_name: str,
    usage: Mapping[str, Any],
) -> ModelUsage:
    input_tokens = int(usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    input_details = usage.get("input_token_details") or {}
    cache_read = int(input_details.get("cache_read") or 0)

    pricing = resolve_pricing(provider, model_name) if provider else None
    cost: float | None = None
    if pricing is not None:
        cached_rate = (
            pricing.cached_input if pricing.cached_input is not None else pricing.input
        )
        billable_input = max(input_tokens - cache_read, 0)
        cost = round(
            (
                billable_input * pricing.input
                + cache_read * cached_rate
                + output_tokens * pricing.output
            )
            / _TOKENS_PER_UNIT,
            6,
        )

    return ModelUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_read_tokens=cache_read,
        cost_usd=cost,
    )


def summarize_usage(
    provider: LLMProvider | None,
    usage_by_model: Mapping[str, Mapping[str, Any]],
) -> ReviewUsage:
    """Price per-model usage totals (e.g. UsageMetadataCallbackHandler output).

    total_cost_usd is None when any involved model lacks a pricing entry —
    an honest "unknown" beats a silent underestimate; the per-model
    breakdown still shows what was priced.
    """
    by_model: dict[str, ModelUsage] = {}
    total_input = 0
    total_output = 0
    # Empty usage means "no data", not "free": stay None until priced.
    total_cost: float | None = 0.0 if usage_by_model else None

    for model_name, usage in usage_by_model.items():
        entry = _model_usage(provider, model_name, usage)
        by_model[model_name] = entry
        total_input += entry.input_tokens
        total_output += entry.output_tokens
        if total_cost is not None and entry.cost_usd is not None:
            total_cost += entry.cost_usd
        else:
            total_cost = None

    return ReviewUsage(
        input_tokens=total_input,
        output_tokens=total_output,
        total_cost_usd=round(total_cost, 6) if total_cost is not None else None,
        by_model=by_model,
    )

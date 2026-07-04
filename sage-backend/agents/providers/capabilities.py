"""Model capability registry.

Resolves best-effort capability metadata (vision/tools/reasoning, context and
output limits) for provider models from a vendored JSON registry, following
the pattern used by Cline/Roo, models.dev and LiteLLM. Ollama is not in the
registry: its capabilities come live from /api/show (see ollama provider).
"""

import json
from fnmatch import fnmatch
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

from schemas.provider.provider import LLMProvider, ModelCapabilities

_REGISTRY_PATH = Path(__file__).parent / "model_capabilities.json"


class _CapabilityRule(BaseModel):
    match: list[str]
    supports_vision: bool | None = None
    supports_tools: bool | None = None
    supports_reasoning: bool | None = None
    context_window: int | None = None
    max_output_tokens: int | None = None


class _ProviderRules(BaseModel):
    denylist: list[str] = Field(default_factory=list)
    models: list[_CapabilityRule] = Field(default_factory=list)


@lru_cache(maxsize=1)
def _load_registry() -> dict[str, _ProviderRules]:
    raw = json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))
    return {
        provider: _ProviderRules.model_validate(rules)
        for provider, rules in raw.items()
        if not provider.startswith("_")
    }


def _normalize(model_name: str) -> str:
    return model_name.removeprefix("models/").lower()


def is_denylisted(provider: LLMProvider, model_name: str) -> bool:
    """Whether the model is a known non-chat model (embedding, audio, ...)."""
    rules = _load_registry().get(provider.value)
    if rules is None:
        return False
    name = _normalize(model_name)
    return any(fnmatch(name, pattern) for pattern in rules.denylist)


def resolve_capabilities(
    provider: LLMProvider,
    model_name: str,
) -> ModelCapabilities | None:
    """Look up capabilities for a model; None if unknown. First match wins."""
    rules = _load_registry().get(provider.value)
    if rules is None:
        return None

    name = _normalize(model_name)
    for rule in rules.models:
        if any(fnmatch(name, pattern) for pattern in rule.match):
            return ModelCapabilities(
                supports_vision=rule.supports_vision,
                supports_tools=rule.supports_tools,
                supports_reasoning=rule.supports_reasoning,
                context_window=rule.context_window,
                max_output_tokens=rule.max_output_tokens,
            )
    return None

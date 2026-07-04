from __future__ import annotations

import hashlib
import threading
from typing import TYPE_CHECKING, ClassVar, Literal, assert_never

from pydantic import BaseModel

from agents.common.providers.google import GoogleChatProvider
from agents.common.providers.openai import OpenAIChatProvider
from agents.common.providers.rate_limiting import (
    AdaptiveRateLimiter,
    RateLimitFeedbackHandler,
)
from agents.common.providers.settings import ChatModelSettings, ReasoningLevel
from schemas.provider.provider import (
    GoogleProviderConfig,
    LLMProvider,
    ModelInfo,
    OllamaProviderConfig,
    OpenAIProviderConfig,
    ProviderConfig,
)

if TYPE_CHECKING:
    from langchain_core.language_models.chat_models import BaseChatModel

    from agents.common.providers.base import BaseChatProvider
    from agents.common.providers.ollama import OllamaChatProvider
    from utils.config import Config


def _get_ollama_chat_provider() -> type[OllamaChatProvider]:
    from agents.common.providers.ollama import OllamaChatProvider  # noqa: PLC0415

    return OllamaChatProvider


class FactoryDefaults(BaseModel):
    """System-level model defaults; overridden from Config at app startup."""

    small_timeout: int = 180
    large_timeout: int = 300
    max_retries: int = 1
    reasoning_level: ReasoningLevel | None = "low"
    max_output_tokens: int | None = 65536
    google_temperature: float = 1.0
    openai_temperature: float = 0.0
    ollama_temperature: float = 0.0
    ollama_num_ctx: int = 32768
    google_rate_limit_rps: float = 30.0
    openai_rate_limit_rps: float = 10.0


class ModelFactory:
    _defaults: ClassVar[FactoryDefaults] = FactoryDefaults()

    # Providers enforce limits per API key *and* per model (gpt-5 and
    # gpt-5-mini draw from separate quota pools), so limiters are keyed by
    # (credential, model) instead of being shared process-wide across users.
    _rate_limiters: ClassVar[dict[str, AdaptiveRateLimiter]] = {}
    _rate_limiters_lock: ClassVar[threading.Lock] = threading.Lock()

    @classmethod
    def configure(cls, config: Config) -> None:
        """Load defaults from app Config. Called once at startup."""
        cls._defaults = FactoryDefaults(
            small_timeout=config.chat_small_timeout,
            large_timeout=config.chat_large_timeout,
            max_retries=config.chat_max_retries,
            reasoning_level=config.chat_reasoning_level,
            max_output_tokens=config.chat_max_output_tokens,
            google_temperature=config.google_chat_temperature,
            openai_temperature=config.openai_chat_temperature,
            ollama_temperature=config.ollama_chat_temperature,
            ollama_num_ctx=config.ollama_num_ctx,
            google_rate_limit_rps=config.google_rate_limit_rps,
            openai_rate_limit_rps=config.openai_rate_limit_rps,
        )
        with cls._rate_limiters_lock:
            cls._rate_limiters.clear()

    @classmethod
    def _resolve_settings(
        cls,
        provider: LLMProvider,
        size: Literal["large", "small"],
        timeout: int | None,
    ) -> ChatModelSettings:
        defaults = cls._defaults

        if provider == LLMProvider.GOOGLE:
            temperature = defaults.google_temperature
        elif provider == LLMProvider.OPENAI:
            temperature = defaults.openai_temperature
        elif provider == LLMProvider.OLLAMA:
            temperature = defaults.ollama_temperature
        else:
            assert_never(provider)

        if timeout is None:
            timeout = (
                defaults.large_timeout if size == "large" else defaults.small_timeout
            )

        return ChatModelSettings(
            temperature=temperature,
            timeout=timeout,
            max_retries=defaults.max_retries,
            reasoning_level=defaults.reasoning_level,
            max_output_tokens=defaults.max_output_tokens,
            num_ctx=defaults.ollama_num_ctx if provider == LLMProvider.OLLAMA else None,
        )

    @classmethod
    def _get_rate_limiter(
        cls,
        config: ProviderConfig,
        model_name: str,
    ) -> AdaptiveRateLimiter | None:
        if isinstance(config, GoogleProviderConfig):
            rps = cls._defaults.google_rate_limit_rps
            credential = config.api_key
        elif isinstance(config, OpenAIProviderConfig):
            rps = cls._defaults.openai_rate_limit_rps
            credential = config.api_key
        else:
            # Ollama is a local service; no rate limiting.
            return None

        digest = hashlib.sha256(credential.encode()).hexdigest()[:16]
        key = f"{config.provider.value}:{digest}:{model_name}"

        with cls._rate_limiters_lock:
            limiter = cls._rate_limiters.get(key)
            if limiter is None:
                limiter = AdaptiveRateLimiter(requests_per_second=rps)
                cls._rate_limiters[key] = limiter
        return limiter

    @classmethod
    def create_chat_model(
        cls,
        config: ProviderConfig,
        size: Literal["large", "small"],
        timeout: int | None = None,
    ) -> BaseChatModel:
        model_name = (
            config.chat_model_large if size == "large" else config.chat_model_small
        )
        settings = cls._resolve_settings(config.provider, size, timeout)

        provider_instance: BaseChatProvider
        if isinstance(config, GoogleProviderConfig):
            provider_instance = GoogleChatProvider(
                model_name,
                api_key=config.api_key,
                settings=settings,
            )
        elif isinstance(config, OpenAIProviderConfig):
            provider_instance = OpenAIChatProvider(
                model_name,
                api_key=config.api_key,
                settings=settings,
            )
        elif isinstance(config, OllamaProviderConfig):
            provider_instance = _get_ollama_chat_provider()(
                model_name,
                endpoint=config.endpoint,
                settings=settings,
            )
        else:
            assert_never(config)

        model = provider_instance.create()

        rate_limiter = cls._get_rate_limiter(config, model_name)
        if rate_limiter:
            model.rate_limiter = rate_limiter
            # Feed response headers / 429s back into the shared limiter so
            # every model on this (credential, model) pool adapts together.
            model.callbacks = [RateLimitFeedbackHandler(rate_limiter)]

        return model

    @classmethod
    async def list_models(
        cls,
        provider: LLMProvider,
        api_key: str | None = None,
        endpoint: str | None = None,
    ) -> list[ModelInfo]:
        """List available chat models for a provider, with capability metadata.

        Known non-chat models (embeddings, audio, ...) are filtered out;
        capability data is best-effort and None when unknown.

        Args:
            provider: The LLM provider
            api_key: API key (required for OpenAI, Google)
            endpoint: Endpoint (required for Ollama)

        Raises:
            ValueError: If required parameters are missing
            AppError: If model listing fails (invalid key, connection error, etc.)
        """
        if provider == LLMProvider.OPENAI:
            if not api_key:
                msg = "API key required for OpenAI"
                raise ValueError(msg)
            models = await OpenAIChatProvider.list_models(api_key=api_key)
        elif provider == LLMProvider.GOOGLE:
            if not api_key:
                msg = "API key required for Google"
                raise ValueError(msg)
            models = await GoogleChatProvider.list_models(api_key=api_key)
        elif provider == LLMProvider.OLLAMA:
            if not endpoint:
                msg = "Base URL required for Ollama"
                raise ValueError(msg)
            models = await _get_ollama_chat_provider().list_models(endpoint=endpoint)
        else:
            assert_never(provider)

        return sorted(models, key=lambda m: m.name)

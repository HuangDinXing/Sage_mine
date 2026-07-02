from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Literal, assert_never

from langchain_core.rate_limiters import InMemoryRateLimiter

from agents.common.providers.google import GoogleChatProvider
from agents.common.providers.openai import OpenAIChatProvider
from schemas.provider.provider import LLMProvider, ModelInfo, ProviderConfig

if TYPE_CHECKING:
    from langchain_core.language_models.chat_models import BaseChatModel

    from agents.common.providers.base import BaseChatProvider


def _get_ollama_chat_provider() -> type[BaseChatProvider]:
    from agents.common.providers.ollama import OllamaChatProvider  # noqa: PLC0415

    return OllamaChatProvider


class ModelFactory:
    _chat_providers: ClassVar[dict[LLMProvider, type[BaseChatProvider]]] = {
        LLMProvider.GOOGLE: GoogleChatProvider,
        LLMProvider.OPENAI: OpenAIChatProvider,
    }

    _rate_limiters: ClassVar[dict[LLMProvider, InMemoryRateLimiter]] = {
        LLMProvider.GOOGLE: InMemoryRateLimiter(
            requests_per_second=30,
            check_every_n_seconds=0.05,
            max_bucket_size=50,
        ),
        LLMProvider.OPENAI: InMemoryRateLimiter(
            requests_per_second=10,
            check_every_n_seconds=0.1,
            max_bucket_size=10,
        ),
    }

    _size_defaults: ClassVar[dict[str, dict[str, object]]] = {
        "small": {
            "timeout": 180,
            "max_retries": 1,
            "thinking_level": "low",
            "max_output_tokens": 65536,
        },
        "large": {
            "timeout": 300,
            "max_retries": 1,
            "thinking_level": "low",
            "max_output_tokens": 65536,
        },
    }

    @classmethod
    def _get_chat_provider(cls, provider: LLMProvider) -> type[BaseChatProvider]:
        if provider == LLMProvider.OLLAMA:
            return _get_ollama_chat_provider()

        provider_class = cls._chat_providers.get(provider)

        if provider_class is None:
            msg = f"Unsupported chat provider: {provider}"
            raise ValueError(msg)

        return provider_class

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
        provider_class = cls._get_chat_provider(config.provider)

        size_defaults = {**cls._size_defaults[size]}
        if timeout is not None:
            size_defaults["timeout"] = timeout

        provider_instance = provider_class(
            model=model_name,
            **config.model_dump(
                exclude={"provider", "chat_model_large", "chat_model_small"},
            ),
            **size_defaults,
        )

        model = provider_instance.create()

        rate_limiter = cls._rate_limiters.get(config.provider)
        if rate_limiter:
            model.rate_limiter = rate_limiter

        return model

    @classmethod
    async def list_models(
        cls,
        provider: LLMProvider,
        api_key: str | None = None,
        endpoint: str | None = None,
    ) -> list[ModelInfo]:
        """List available chat models for a provider.

        Args:
            provider: The LLM provider
            api_key: API key (required for OpenAI, Google)
            endpoint: Endpoint (required for Ollama)

        Returns:
            List of ModelInfo objects with name and type

        Raises:
            ValueError: If required parameters are missing
            AppError: If model listing fails (invalid key, connection error, etc.)
        """
        if provider == LLMProvider.OPENAI:
            if not api_key:
                msg = "API key required for OpenAI"
                raise ValueError(msg)
            chat_provider = cls._get_chat_provider(LLMProvider.OPENAI)
            chat_models = await chat_provider.list_models(api_key=api_key)
            return sorted(chat_models, key=lambda m: m.name)

        if provider == LLMProvider.GOOGLE:
            if not api_key:
                msg = "API key required for Google"
                raise ValueError(msg)
            chat_provider = cls._get_chat_provider(LLMProvider.GOOGLE)
            chat_models = await chat_provider.list_models(api_key=api_key)
            return sorted(chat_models, key=lambda m: m.name)

        if provider == LLMProvider.OLLAMA:
            if not endpoint:
                msg = "Base URL required for Ollama"
                raise ValueError(msg)
            chat_provider = cls._get_chat_provider(LLMProvider.OLLAMA)
            chat_models = await chat_provider.list_models(endpoint=endpoint)
            return sorted(chat_models, key=lambda m: m.name)

        assert_never(provider)

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, assert_never

from langchain_core.rate_limiters import InMemoryRateLimiter

from agents.common.providers.google import GoogleChatProvider, GoogleEmbeddingProvider
from agents.common.providers.openai import OpenAIChatProvider, OpenAIEmbeddingProvider
from schemas.provider.provider import LLMProvider, ModelInfo, ProviderConfig

if TYPE_CHECKING:
    from langchain_core.embeddings import Embeddings
    from langchain_core.language_models.chat_models import BaseChatModel

    from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider


def _get_ollama_providers() -> tuple[
    type[BaseChatProvider],
    type[BaseEmbeddingProvider],
]:
    from agents.common.providers.ollama import (  # noqa: PLC0415
        OllamaChatProvider,
        OllamaEmbeddingProvider,
    )

    return OllamaChatProvider, OllamaEmbeddingProvider


class ModelFactory:
    _chat_providers: ClassVar[dict[LLMProvider, type[BaseChatProvider]]] = {
        LLMProvider.GOOGLE: GoogleChatProvider,
        LLMProvider.OPENAI: OpenAIChatProvider,
    }

    _embedding_providers: ClassVar[dict[LLMProvider, type[BaseEmbeddingProvider]]] = {
        LLMProvider.GOOGLE: GoogleEmbeddingProvider,
        LLMProvider.OPENAI: OpenAIEmbeddingProvider,
    }

    _rate_limiters: ClassVar[dict[LLMProvider, InMemoryRateLimiter]] = {
        LLMProvider.GOOGLE: InMemoryRateLimiter(
            requests_per_second=25,
            check_every_n_seconds=0.05,
            max_bucket_size=50,
        ),
        LLMProvider.OPENAI: InMemoryRateLimiter(
            requests_per_second=10,
            check_every_n_seconds=0.1,
            max_bucket_size=10,
        ),
    }

    @classmethod
    def _get_chat_provider(cls, provider: LLMProvider) -> type[BaseChatProvider]:
        if provider == LLMProvider.OLLAMA:
            chat, _ = _get_ollama_providers()
            return chat

        provider_class = cls._chat_providers.get(provider)

        if provider_class is None:
            msg = f"Unsupported chat provider: {provider}"
            raise ValueError(msg)

        return provider_class

    @classmethod
    def _get_embedding_provider(
        cls,
        provider: LLMProvider,
    ) -> type[BaseEmbeddingProvider]:
        if provider == LLMProvider.OLLAMA:
            _, embedding = _get_ollama_providers()
            return embedding
        provider_class = cls._embedding_providers.get(provider)
        if provider_class is None:
            msg = f"Unsupported embedding provider: {provider}"
            raise ValueError(msg)
        return provider_class

    @classmethod
    def create_chat_model(
        cls,
        config: ProviderConfig,
    ) -> BaseChatModel:
        provider_class = cls._get_chat_provider(config.provider)

        provider_instance = provider_class(
            model=config.chat_model,
            **config.model_dump(
                exclude={"provider", "chat_model", "embedding_model"},
            ),
        )

        model = provider_instance.create()

        rate_limiter = cls._rate_limiters.get(config.provider)
        if rate_limiter:
            model.rate_limiter = rate_limiter

        return model

    @classmethod
    def create_embedding(
        cls,
        config: ProviderConfig,
    ) -> Embeddings:
        provider_class = cls._get_embedding_provider(config.provider)

        provider_instance = provider_class(
            model=config.embedding_model,
            **config.model_dump(
                exclude={"provider", "chat_model", "embedding_model"},
            ),
        )

        return provider_instance.create()

    @classmethod
    async def list_models(  # noqa: C901
        cls,
        provider: LLMProvider,
        api_key: str | None = None,
        endpoint: str | None = None,
    ) -> list[ModelInfo]:
        """List available models for a provider.

        Returns both chat and embedding models with type classification.

        Args:
            provider: The LLM provider
            api_key: API key (required for OpenAI, Google)
            endpoint: Endpoint (required for Ollama)

        Returns:
            List of ModelInfo objects with name and type

        Raises:
            ValueError: If required parameters are missing
            Exception: If model listing fails
        """
        if provider == LLMProvider.OPENAI:
            if not api_key:
                msg = "API key required for OpenAI"
                raise ValueError(msg)
            chat_provider = cls._get_chat_provider(LLMProvider.OPENAI)
            embedding_provider = cls._get_embedding_provider(LLMProvider.OPENAI)

            chat_models = await chat_provider.list_models(api_key=api_key)
            embedding_models = await embedding_provider.list_models(api_key=api_key)

            # Merge and deduplicate
            model_dict = {model.name: model for model in chat_models}
            for model in embedding_models:
                if model.name not in model_dict:
                    model_dict[model.name] = model

            return sorted(model_dict.values(), key=lambda m: m.name)

        if provider == LLMProvider.GOOGLE:
            if not api_key:
                msg = "API key required for Google"
                raise ValueError(msg)
            chat_provider = cls._get_chat_provider(LLMProvider.GOOGLE)
            embedding_provider = cls._get_embedding_provider(LLMProvider.GOOGLE)

            chat_models = await chat_provider.list_models(api_key=api_key)
            embedding_models = await embedding_provider.list_models(api_key=api_key)

            # Merge and deduplicate
            model_dict = {model.name: model for model in chat_models}
            for model in embedding_models:
                if model.name not in model_dict:
                    model_dict[model.name] = model

            return sorted(model_dict.values(), key=lambda m: m.name)

        if provider == LLMProvider.OLLAMA:
            if not endpoint:
                msg = "Base URL required for Ollama"
                raise ValueError(msg)
            chat_provider = cls._get_chat_provider(LLMProvider.OLLAMA)
            embedding_provider = cls._get_embedding_provider(LLMProvider.OLLAMA)

            chat_models = await chat_provider.list_models(endpoint=endpoint)
            embedding_models = await embedding_provider.list_models(endpoint=endpoint)

            # Merge and deduplicate
            model_dict = {model.name: model for model in chat_models}
            for model in embedding_models:
                if model.name not in model_dict:
                    model_dict[model.name] = model

            return sorted(model_dict.values(), key=lambda m: m.name)

        assert_never(provider)

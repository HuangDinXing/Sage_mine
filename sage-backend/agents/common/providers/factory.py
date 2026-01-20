from typing import ClassVar

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from agents.common.providers.google import GoogleChatProvider, GoogleEmbeddingProvider
from agents.common.providers.ollama import OllamaChatProvider, OllamaEmbeddingProvider
from agents.common.providers.openai import OpenAIChatProvider, OpenAIEmbeddingProvider
from models.provider.provider import LLMProvider, ProviderConfig


class ModelFactory:
    _chat_providers: ClassVar[dict[LLMProvider, type[BaseChatProvider]]] = {
        LLMProvider.GOOGLE: GoogleChatProvider,
        LLMProvider.OPENAI: OpenAIChatProvider,
        LLMProvider.OLLAMA: OllamaChatProvider,
    }

    _embedding_providers: ClassVar[dict[LLMProvider, type[BaseEmbeddingProvider]]] = {
        LLMProvider.GOOGLE: GoogleEmbeddingProvider,
        LLMProvider.OPENAI: OpenAIEmbeddingProvider,
        LLMProvider.OLLAMA: OllamaEmbeddingProvider,
    }

    @classmethod
    def create_chat_model(
        cls,
        config: ProviderConfig,
    ) -> BaseChatModel:
        provider_class = cls._chat_providers.get(config.provider)

        provider_instance = provider_class(
            model=config.chat_model,
            **config.model_dump(
                exclude={"provider", "chat_model", "embedding_model"},
            ),
        )

        return provider_instance.create()

    @classmethod
    def create_embedding(
        cls,
        config: ProviderConfig,
    ) -> Embeddings:
        provider_class = cls._embedding_providers.get(config.provider)

        provider_instance = provider_class(
            model=config.embedding_model,
            **config.model_dump(
                exclude={"provider", "chat_model", "embedding_model"},
            ),
        )

        return provider_instance.create()

    @classmethod
    async def list_models(
        cls,
        provider: LLMProvider,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> list[str]:
        """List available models for a provider.

        Args:
            provider: The LLM provider
            api_key: API key (required for OpenAI, Google)
            base_url: Base URL (required for Ollama)

        Returns:
            List of model IDs/names

        Raises:
            ValueError: If required parameters are missing
            Exception: If model listing fails
        """
        if provider == LLMProvider.OPENAI:
            if not api_key:
                msg = "API key required for OpenAI"
                raise ValueError(msg)
            provider_class = cls._chat_providers[LLMProvider.OPENAI]
            return await provider_class.list_models(api_key=api_key)

        if provider == LLMProvider.GOOGLE:
            if not api_key:
                msg = "API key required for Google"
                raise ValueError(msg)
            provider_class = cls._chat_providers[LLMProvider.GOOGLE]
            return await provider_class.list_models(api_key=api_key)

        if provider == LLMProvider.OLLAMA:
            if not base_url:
                msg = "Base URL required for Ollama"
                raise ValueError(msg)
            provider_class = cls._chat_providers[LLMProvider.OLLAMA]
            return await provider_class.list_models(base_url=base_url)

        msg = f"Unsupported provider: {provider}"
        raise ValueError(msg)

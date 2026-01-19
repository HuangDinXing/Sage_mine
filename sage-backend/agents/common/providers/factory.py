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

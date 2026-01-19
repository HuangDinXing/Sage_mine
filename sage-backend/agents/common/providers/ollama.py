from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama, OllamaEmbeddings

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider


class OllamaChatProvider(BaseChatProvider):
    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str | None = None,
        temperature: float = 0.0,
        **kwargs: object,
    ) -> None:
        super().__init__(model, api_key, temperature, **kwargs)
        self._base_url = base_url

    def create(self) -> BaseChatModel:
        return ChatOllama(
            model=self._model,
            base_url=self._base_url,
            temperature=self._temperature,
        )


class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str | None = None,
        **kwargs: object,
    ) -> None:
        super().__init__(model, api_key, **kwargs)
        self._base_url = base_url

    def create(self) -> Embeddings:
        return OllamaEmbeddings(
            model=self._model,
            base_url=self._base_url,
        )

import httpx
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama, OllamaEmbeddings

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from utils.logging_config import get_logger

logger = get_logger(__name__)


async def _list_ollama_models(endpoint: str) -> list[str]:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{endpoint}/api/tags")
            response.raise_for_status()
            data = response.json()
            return [model["name"] for model in data.get("models", [])]
    except Exception as e:
        logger.exception(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        raise


class OllamaChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._endpoint = kwargs.get("endpoint", "http://localhost:11434")
        self._temperature = kwargs.get("temperature", 0.0)

    def create(self) -> BaseChatModel:
        return ChatOllama(
            model=self._model,
            base_url=self._endpoint,
            temperature=self._temperature,
        )

    @staticmethod
    async def list_models(endpoint: str) -> list[str]:
        return await _list_ollama_models(endpoint)


class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._endpoint = kwargs.get("endpoint", "http://localhost:11434")

    def create(self) -> Embeddings:
        return OllamaEmbeddings(
            model=self._model,
            base_url=self._endpoint,
        )

    @staticmethod
    async def list_models(endpoint: str) -> list[str]:
        return await _list_ollama_models(endpoint)

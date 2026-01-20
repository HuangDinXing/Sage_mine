import httpx
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama, OllamaEmbeddings

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from utils.logging_config import get_logger

logger = get_logger(__name__)


async def _list_ollama_models(base_url: str) -> list[str]:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{base_url}/api/tags")
            response.raise_for_status()
            data = response.json()
            return [model["name"] for model in data.get("models", [])]
    except Exception as e:
        logger.exception(
            "ollama_model_list_failed",
            base_url=base_url,
            error=str(e),
        )
        raise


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

    @staticmethod
    async def list_models(base_url: str) -> list[str]:
        return await _list_ollama_models(base_url)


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

    @staticmethod
    async def list_models(base_url: str) -> list[str]:
        return await _list_ollama_models(base_url)

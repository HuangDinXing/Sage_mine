import httpx
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from pydantic import SecretStr

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from utils.logging_config import get_logger

logger = get_logger(__name__)


async def _list_google_models(api_key: str) -> list[str]:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://generativelanguage.googleapis.com/v1/models",
                params={"key": api_key},
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()
            return [
                model["name"].replace("models/", "") for model in data.get("models", [])
            ]
    except Exception as e:
        logger.exception("google_model_list_failed", error=str(e))
        raise


class GoogleChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")
        self._temperature = kwargs.get("temperature", 0.0)

    def create(self) -> BaseChatModel:
        return ChatGoogleGenerativeAI(
            model=self._model,
            api_key=self._api_key,
            temperature=self._temperature,
        )

    @staticmethod
    async def list_models(api_key: str) -> list[str]:
        return await _list_google_models(api_key)


class GoogleEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")

    def create(self) -> Embeddings:
        return GoogleGenerativeAIEmbeddings(
            model=self._model,
            api_key=SecretStr(self._api_key) if self._api_key else None,
        )

    @staticmethod
    async def list_models(api_key: str) -> list[str]:
        return await _list_google_models(api_key)

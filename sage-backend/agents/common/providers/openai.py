import openai
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from utils.logging_config import get_logger

logger = get_logger(__name__)


async def _list_openai_models(api_key: str) -> list[str]:
    try:
        client = openai.AsyncOpenAI(api_key=api_key)
        models = await client.models.list()
        return [model.id for model in models.data]
    except Exception as e:
        logger.exception("openai_model_list_failed", error=str(e))
        raise


class OpenAIChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")
        self._temperature = kwargs.get("temperature", 0.0)

    def create(self) -> BaseChatModel:
        return ChatOpenAI(
            model=self._model,
            api_key=self._api_key,
            temperature=self._temperature,
        )

    @staticmethod
    async def list_models(api_key: str) -> list[str]:
        return await _list_openai_models(api_key)


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")

    def create(self) -> Embeddings:
        return OpenAIEmbeddings(
            model=self._model,
            api_key=self._api_key,
        )

    @staticmethod
    async def list_models(api_key: str) -> list[str]:
        return await _list_openai_models(api_key)

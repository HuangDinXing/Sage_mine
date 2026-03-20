import openai
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import SecretStr

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from schemas.provider.provider import ModelInfo, ModelType
from utils.logging_config import get_logger

logger = get_logger(__name__)


async def _list_openai_models(api_key: str) -> list[ModelInfo]:
    client = openai.AsyncOpenAI(api_key=api_key)
    try:
        models = await client.models.list()
        return [ModelInfo(name=model.id, type=ModelType.CHAT) for model in models.data]
    except openai.AuthenticationError as e:
        logger.exception("openai_model_list_failed", error=str(e))
        msg = "Invalid OpenAI API key. Please check your credentials."
        raise ValueError(msg) from e
    except openai.APIConnectionError as e:
        logger.exception("openai_model_list_failed", error=str(e))
        msg = "Failed to connect to OpenAI API. Please check your network connection."
        raise ValueError(msg) from e
    except openai.RateLimitError as e:
        logger.exception("openai_model_list_failed", error=str(e))
        msg = "OpenAI API rate limit exceeded. Please try again later."
        raise ValueError(msg) from e
    except openai.APIError as e:
        logger.exception("openai_model_list_failed", error=str(e))
        # For OpenAI API errors, extract message if available, otherwise use generic
        msg = (
            getattr(e, "message", None)
            or "Failed to retrieve models from OpenAI API. Please try again later."
        )
        raise ValueError(msg) from e
    except Exception as e:
        logger.exception("openai_model_list_failed", error=str(e))
        # For any other unexpected errors, return generic message
        msg = "Failed to retrieve models from OpenAI API. Please check your configuration and try again."
        raise ValueError(msg) from e
    finally:
        await client.close()


class OpenAIChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")
        self._temperature = kwargs.get("temperature", 0.0)

    def create(self) -> BaseChatModel:
        api_key = None

        if self._api_key and isinstance(self._api_key, str):
            api_key = SecretStr(self._api_key)

        temperature = (
            float(self._temperature)
            if isinstance(self._temperature, (int, float, str))
            else 0.0
        )

        return ChatOpenAI(
            model=self._model,
            api_key=api_key,
            temperature=temperature,
        )

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        api_key = kwargs.get("api_key")

        if not isinstance(api_key, str):
            msg = "api_key is required and must be a string"
            raise TypeError(msg)

        return await _list_openai_models(api_key)


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")

    def create(self) -> Embeddings:
        api_key = None
        if self._api_key and isinstance(self._api_key, str):
            api_key = SecretStr(self._api_key)
        return OpenAIEmbeddings(
            model=self._model,
            api_key=api_key,
        )

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        api_key = kwargs.get("api_key")

        if not isinstance(api_key, str):
            msg = "api_key is required and must be a string"
            raise TypeError(msg)

        models = await _list_openai_models(api_key)

        for model in models:
            model.type = ModelType.EMBEDDING

        return models

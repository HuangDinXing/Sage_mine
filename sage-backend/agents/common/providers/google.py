from google import genai
from google.genai import errors as genai_errors
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from pydantic import SecretStr

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from models.provider.provider import ModelInfo, ModelType
from utils.logging_config import get_logger

logger = get_logger(__name__)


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
    async def list_models(api_key: str) -> list[ModelInfo]:
        try:
            client = genai.Client(api_key=api_key)
            models = client.models.list()

            chat_models = [
                model
                for model in models
                if "generateContent" in model.supported_actions
            ]

            return [
                ModelInfo(name=model.name, type=ModelType.CHAT) for model in chat_models
            ]
        except genai_errors.ClientError as e:
            logger.exception("google_model_list_failed", error=str(e))
            raise ValueError(e.message) from e
        except Exception as e:
            logger.exception("google_model_list_failed", error=str(e))
            msg = "Failed to retrieve models from Google API. Please check your configuration and try again."
            raise ValueError(msg) from e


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
    async def list_models(api_key: str) -> list[ModelInfo]:
        try:
            client = genai.Client(api_key=api_key)
            models = client.models.list()

            embedding_models = [
                model for model in models if "embedContent" in model.supported_actions
            ]

            return [
                ModelInfo(name=model.name, type=ModelType.EMBEDDING)
                for model in embedding_models
            ]
        except genai_errors.ClientError as e:
            logger.exception("google_model_list_failed", error=str(e))
            raise ValueError(e.message) from e
        except Exception as e:
            logger.exception("google_model_list_failed", error=str(e))
            msg = "Failed to retrieve models from Google API. Please check your configuration and try again."
            raise ValueError(msg) from e

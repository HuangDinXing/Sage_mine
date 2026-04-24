import structlog
from google import genai
from google.genai import errors as genai_errors
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from pydantic import SecretStr

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from schemas.provider.provider import ModelInfo, ModelType

logger = structlog.get_logger()


class GoogleChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")
        self._temperature = kwargs.get("temperature", 0.0)

    def create(self) -> BaseChatModel:
        api_key = self._api_key if isinstance(self._api_key, str) else None
        temperature = (
            float(self._temperature)
            if isinstance(self._temperature, (int, float, str))
            else 0.0
        )
        return ChatGoogleGenerativeAI(
            model=self._model,
            api_key=api_key,
            temperature=temperature,
            timeout=300,
            max_retries=6,
        )

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        api_key = kwargs.get("api_key")

        if not isinstance(api_key, str):
            msg = "api_key is required and must be a string"
            raise TypeError(msg)

        try:
            client = genai.Client(api_key=api_key)
            models = client.models.list()

            chat_models = [
                model
                for model in models
                if model.supported_actions
                and "generateContent" in model.supported_actions
            ]

            return [
                ModelInfo(name=model.name, type=ModelType.CHAT)
                for model in chat_models
                if model.name
            ]
        except genai_errors.ClientError as e:
            logger.exception("google_model_list_failed", error=str(e))
            raise ValueError(e.message) from e
        except Exception as e:
            logger.exception("google_model_list_failed", error=str(e))
            msg = "Failed to retrieve models from Google API. Please check your configuration and try again."
            raise ValueError(msg) from e
        finally:
            client.close()


class GoogleEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")

    def create(self) -> Embeddings:
        api_key = None

        if self._api_key and isinstance(self._api_key, str):
            api_key = SecretStr(self._api_key)

        return GoogleGenerativeAIEmbeddings(
            model=self._model,
            api_key=api_key,
        )

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        api_key = kwargs.get("api_key")

        if not isinstance(api_key, str):
            msg = "api_key is required and must be a string"
            raise TypeError(msg)

        try:
            client = genai.Client(api_key=api_key)
            models = client.models.list()

            embedding_models = [
                model
                for model in models
                if model.supported_actions and "embedContent" in model.supported_actions
            ]

            return [
                ModelInfo(name=model.name, type=ModelType.EMBEDDING)
                for model in embedding_models
                if model.name
            ]
        except genai_errors.ClientError as e:
            logger.exception("google_model_list_failed", error=str(e))
            raise ValueError(e.message) from e
        except Exception as e:
            logger.exception("google_model_list_failed", error=str(e))
            msg = "Failed to retrieve models from Google API. Please check your configuration and try again."
            raise ValueError(msg) from e

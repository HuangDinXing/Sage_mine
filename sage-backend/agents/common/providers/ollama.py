import httpx
from dependency_injector.wiring import Provide, inject
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama, OllamaEmbeddings

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider
from core.containers import ApplicationContainer
from schemas.provider.provider import ModelInfo, ModelType
from utils.logging_config import get_logger

logger = get_logger(__name__)


@inject
async def _list_ollama_models(
    endpoint: str,
    http_client: httpx.AsyncClient = Provide[ApplicationContainer.http_client],
) -> list[ModelInfo]:
    try:
        response = await http_client.get(f"{endpoint}/api/tags")
        response.raise_for_status()
        data = response.json()
        return [
            ModelInfo(
                name=model["name"],
                type=ModelType.CHAT,
            )
            for model in data.get("models", [])
        ]
    except httpx.ConnectError as e:
        logger.exception(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        msg = f"Failed to connect to Ollama at {endpoint}. Please ensure Ollama is running."
        raise ValueError(msg) from e
    except httpx.TimeoutException as e:
        logger.exception(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        msg = (
            f"Connection to Ollama at {endpoint} timed out. Please check the endpoint."
        )
        raise ValueError(msg) from e
    except httpx.HTTPStatusError as e:
        logger.exception(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        msg = f"Ollama API returned error {e.response.status_code}. Please check the endpoint."
        raise ValueError(msg) from e
    except Exception as e:
        logger.exception(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        # For any other unexpected errors, return generic message
        msg = "Failed to retrieve models from Ollama. Please check your configuration and try again."
        raise ValueError(msg) from e


class OllamaChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._endpoint = kwargs.get("endpoint")
        self._temperature = kwargs.get("temperature", 0.0)

    def create(self) -> BaseChatModel:
        base_url = str(self._endpoint) if self._endpoint is not None else None

        temperature = (
            float(self._temperature)
            if isinstance(self._temperature, (int, float, str))
            else 0.0
        )

        return ChatOllama(
            model=self._model,
            base_url=base_url,
            temperature=temperature,
        )

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        endpoint = kwargs.get("endpoint")

        if not isinstance(endpoint, str):
            msg = "endpoint is required and must be a string"
            raise TypeError(msg)

        return await _list_ollama_models(endpoint)


class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._endpoint = kwargs.get("endpoint")

    def create(self) -> Embeddings:
        base_url = str(self._endpoint) if self._endpoint is not None else None

        return OllamaEmbeddings(
            model=self._model,
            base_url=base_url,
        )

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        endpoint = kwargs.get("endpoint")

        if not isinstance(endpoint, str):
            msg = "endpoint is required and must be a string"
            raise TypeError(msg)

        models = await _list_ollama_models(endpoint)

        for model in models:
            model.type = ModelType.EMBEDDING

        return models

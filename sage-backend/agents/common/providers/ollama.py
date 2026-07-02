import httpx
import structlog
from dependency_injector.wiring import Provide, inject
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama

from agents.common.providers.base import BaseChatProvider
from core.containers import ApplicationContainer
from exceptions.exceptions import AppError
from schemas.provider.provider import ModelInfo, ModelType

logger = structlog.get_logger()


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
        logger.warning(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        msg = f"Failed to connect to Ollama at {endpoint}. Please ensure Ollama is running."
        raise AppError(message=msg) from e
    except httpx.TimeoutException as e:
        logger.warning(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        msg = (
            f"Connection to Ollama at {endpoint} timed out. Please check the endpoint."
        )
        raise AppError(message=msg) from e
    except httpx.HTTPStatusError as e:
        logger.warning(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        msg = f"Ollama API returned error {e.response.status_code}. Please check the endpoint."
        raise AppError(message=msg) from e
    except Exception as e:
        logger.exception(
            "ollama_model_list_failed",
            endpoint=endpoint,
            error=str(e),
        )
        msg = "Failed to retrieve models from Ollama. Please check your configuration and try again."
        raise AppError(message=msg) from e


class OllamaChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._endpoint = kwargs.get("endpoint")
        self._temperature = kwargs.get("temperature", 0.0)
        timeout = kwargs.get("timeout", 60)
        self._timeout = int(timeout) if isinstance(timeout, (int, str)) else 60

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
            client_kwargs={"timeout": self._timeout},
        )

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        endpoint = kwargs.get("endpoint")

        if not isinstance(endpoint, str):
            msg = "endpoint is required and must be a string"
            raise TypeError(msg)

        return await _list_ollama_models(endpoint)

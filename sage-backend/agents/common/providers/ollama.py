import asyncio

import httpx
import structlog
from dependency_injector.wiring import Provide, inject
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama

from agents.common.providers.base import BaseChatProvider
from agents.common.providers.settings import ChatModelSettings
from core.containers import ApplicationContainer
from exceptions.exceptions import AppError
from schemas.provider.provider import ModelCapabilities, ModelInfo, ModelType

logger = structlog.get_logger()

_SHOW_CONCURRENCY = 8


async def _fetch_model_capabilities(
    endpoint: str,
    model_name: str,
    http_client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
) -> ModelCapabilities | None:
    """Resolve capabilities via /api/show; None if unavailable (old Ollama)."""
    async with semaphore:
        try:
            response = await http_client.post(
                f"{endpoint}/api/show",
                json={"model": model_name},
            )
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            logger.warning(
                "ollama_model_show_failed",
                endpoint=endpoint,
                model=model_name,
                error=str(e),
            )
            return None

    capability_names = data.get("capabilities")
    if not isinstance(capability_names, list):
        # Ollama < 0.6 has no capabilities field; report unknown, not all-False.
        return None

    model_info = data.get("model_info")
    context_window = None
    if isinstance(model_info, dict):
        context_window = next(
            (
                value
                for key, value in model_info.items()
                if key.endswith(".context_length") and isinstance(value, int)
            ),
            None,
        )

    return ModelCapabilities(
        supports_vision="vision" in capability_names,
        supports_tools="tools" in capability_names,
        supports_reasoning="thinking" in capability_names,
        context_window=context_window,
    )


@inject
async def _list_ollama_models(
    endpoint: str,
    http_client: httpx.AsyncClient = Provide[ApplicationContainer.http_client],
) -> list[ModelInfo]:
    try:
        response = await http_client.get(f"{endpoint}/api/tags")
        response.raise_for_status()
        data = response.json()
        model_names: list[str] = [
            model["name"] for model in data.get("models", []) if model.get("name")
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

    semaphore = asyncio.Semaphore(_SHOW_CONCURRENCY)
    capabilities = await asyncio.gather(
        *(
            _fetch_model_capabilities(endpoint, name, http_client, semaphore)
            for name in model_names
        ),
    )

    return [
        ModelInfo(name=name, type=ModelType.CHAT, capabilities=caps)
        for name, caps in zip(model_names, capabilities, strict=True)
    ]


class OllamaChatProvider(BaseChatProvider):
    def __init__(self, model: str, endpoint: str, settings: ChatModelSettings) -> None:
        super().__init__(model, settings)
        self._endpoint = endpoint

    def create(self) -> BaseChatModel:
        settings = self._settings
        return ChatOllama(
            model=self._model,
            base_url=self._endpoint,
            temperature=settings.temperature,
            # Without num_ctx Ollama uses its own small default (2k-4k) and
            # silently truncates thesis-length inputs.
            num_ctx=settings.num_ctx,
            num_predict=settings.max_output_tokens,
            client_kwargs={"timeout": settings.timeout},
        )

    @staticmethod
    async def list_models(endpoint: str) -> list[ModelInfo]:
        return await _list_ollama_models(endpoint)

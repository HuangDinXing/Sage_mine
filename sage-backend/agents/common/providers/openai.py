import openai
import structlog
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agents.common.providers.base import BaseChatProvider
from exceptions.exceptions import AppError, InvalidAPIKeyError
from schemas.provider.provider import ModelInfo, ModelType

logger = structlog.get_logger()


async def _list_openai_models(api_key: str) -> list[ModelInfo]:
    client = openai.AsyncOpenAI(api_key=api_key)
    try:
        models = await client.models.list()
        return [ModelInfo(name=model.id, type=ModelType.CHAT) for model in models.data]
    except openai.AuthenticationError as e:
        logger.warning("openai_model_list_failed", error=str(e))
        msg = "Invalid OpenAI API key. Please check your credentials."
        raise InvalidAPIKeyError(msg) from e
    except openai.APIConnectionError as e:
        logger.warning("openai_model_list_failed", error=str(e))
        msg = "Failed to connect to OpenAI API. Please check your network connection."
        raise AppError(message=msg) from e
    except openai.RateLimitError as e:
        logger.warning("openai_model_list_failed", error=str(e))
        msg = "OpenAI API rate limit exceeded. Please try again later."
        raise AppError(message=msg) from e
    except openai.APIError as e:
        logger.warning("openai_model_list_failed", error=str(e))
        msg = (
            getattr(e, "message", None)
            or "Failed to retrieve models from OpenAI API. Please try again later."
        )
        raise AppError(message=msg) from e
    except Exception as e:
        logger.exception("openai_model_list_failed", error=str(e))
        msg = "Failed to retrieve models from OpenAI API. Please check your configuration and try again."
        raise AppError(message=msg) from e
    finally:
        await client.close()


class OpenAIChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")
        self._temperature = kwargs.get("temperature", 0.0)
        timeout = kwargs.get("timeout", 60)
        self._timeout = int(timeout) if isinstance(timeout, (int, str)) else 60
        max_retries = kwargs.get("max_retries", 2)
        self._max_retries = (
            int(max_retries) if isinstance(max_retries, (int, str)) else 2
        )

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
            timeout=self._timeout,
            max_retries=self._max_retries,
            # Responses API is required for image content in tool results
            # (read_image); Chat Completions tool messages are text-only.
            use_responses_api=True,
        )

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        api_key = kwargs.get("api_key")

        if not isinstance(api_key, str):
            msg = "api_key is required and must be a string"
            raise TypeError(msg)

        return await _list_openai_models(api_key)

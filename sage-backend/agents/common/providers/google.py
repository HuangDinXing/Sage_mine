import structlog
from google import genai
from google.genai import errors as genai_errors
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

from agents.common.providers.base import BaseChatProvider
from exceptions.exceptions import AppError, InvalidAPIKeyError
from schemas.provider.provider import ModelInfo, ModelType

logger = structlog.get_logger()


class GoogleChatProvider(BaseChatProvider):
    def __init__(self, model: str, **kwargs: object) -> None:
        super().__init__(model, **kwargs)
        self._api_key = kwargs.get("api_key")
        self._temperature = kwargs.get("temperature", 1.0)
        timeout = kwargs.get("timeout", 60)
        self._timeout = int(timeout) if isinstance(timeout, (int, str)) else 60
        max_retries = kwargs.get("max_retries", 2)
        self._max_retries = (
            int(max_retries) if isinstance(max_retries, (int, str)) else 2
        )
        thinking_level = kwargs.get("thinking_level")
        self._thinking_level = (
            thinking_level
            if thinking_level in {"minimal", "low", "medium", "high"}
            else None
        )
        max_output_tokens = kwargs.get("max_output_tokens")
        self._max_output_tokens = (
            int(max_output_tokens)
            if isinstance(max_output_tokens, (int, str))
            else None
        )

    def create(self) -> BaseChatModel:
        api_key = self._api_key if isinstance(self._api_key, str) else None
        temperature = (
            float(self._temperature)
            if isinstance(self._temperature, (int, float, str))
            else 1.0
        )
        kwargs: dict[str, object] = {
            "model": self._model,
            "api_key": api_key,
            "temperature": temperature,
            "timeout": self._timeout,
            "max_retries": self._max_retries,
        }
        if self._thinking_level is not None:
            kwargs["thinking_level"] = self._thinking_level
        if self._max_output_tokens is not None:
            kwargs["max_output_tokens"] = self._max_output_tokens
        return ChatGoogleGenerativeAI(**kwargs)

    @staticmethod
    async def list_models(**kwargs: object) -> list[ModelInfo]:
        api_key = kwargs.get("api_key")

        if not isinstance(api_key, str):
            msg = "api_key is required and must be a string"
            raise TypeError(msg)

        client = genai.Client(api_key=api_key)
        try:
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
            logger.warning("google_model_list_failed", error=str(e))
            # 401/403: wrong credential type; 400 API_KEY_INVALID: malformed key
            if e.code in (401, 403) or "API_KEY_INVALID" in str(e):
                msg = "Invalid Google API key. Please check your credentials."
                raise InvalidAPIKeyError(msg) from e
            msg = (
                e.message
                or "Failed to retrieve models from Google API. Please check your configuration and try again."
            )
            raise AppError(message=msg) from e
        except Exception as e:
            logger.exception("google_model_list_failed", error=str(e))
            msg = "Failed to retrieve models from Google API. Please check your configuration and try again."
            raise AppError(message=msg) from e
        finally:
            client.close()

import structlog
from google import genai
from google.genai import errors as genai_errors
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

from agents.common.providers.base import BaseChatProvider
from agents.common.providers.capabilities import is_denylisted, resolve_capabilities
from agents.common.providers.settings import ChatModelSettings
from exceptions.exceptions import AppError, InvalidAPIKeyError
from schemas.provider.provider import LLMProvider, ModelInfo, ModelType

logger = structlog.get_logger()


class GoogleChatProvider(BaseChatProvider):
    def __init__(self, model: str, api_key: str, settings: ChatModelSettings) -> None:
        super().__init__(model, settings)
        self._api_key = api_key

    def create(self) -> BaseChatModel:
        settings = self._settings
        kwargs: dict[str, object] = {
            "model": self._model,
            "api_key": self._api_key,
            "temperature": settings.temperature,
            "timeout": settings.timeout,
            "max_retries": settings.max_retries,
        }
        if settings.reasoning_level is not None:
            kwargs["thinking_level"] = settings.reasoning_level
        if settings.max_output_tokens is not None:
            kwargs["max_output_tokens"] = settings.max_output_tokens
        return ChatGoogleGenerativeAI(**kwargs)

    @staticmethod
    async def list_models(api_key: str) -> list[ModelInfo]:
        client = genai.Client(api_key=api_key)
        try:
            models = client.models.list()

            chat_models = [
                model
                for model in models
                if model.name
                and model.supported_actions
                and "generateContent" in model.supported_actions
                and not is_denylisted(LLMProvider.GOOGLE, model.name)
            ]

            return [
                ModelInfo(
                    name=model.name,
                    type=ModelType.CHAT,
                    capabilities=resolve_capabilities(LLMProvider.GOOGLE, model.name),
                )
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

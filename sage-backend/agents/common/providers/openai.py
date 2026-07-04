import openai
import structlog
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agents.common.providers.base import BaseChatProvider
from agents.common.providers.capabilities import is_denylisted, resolve_capabilities
from agents.common.providers.settings import ChatModelSettings
from exceptions.exceptions import AppError, InvalidAPIKeyError
from schemas.provider.provider import LLMProvider, ModelInfo, ModelType

logger = structlog.get_logger()


async def _list_openai_models(api_key: str) -> list[ModelInfo]:
    client = openai.AsyncOpenAI(api_key=api_key)
    try:
        models = await client.models.list()
        return [
            ModelInfo(
                name=model.id,
                type=ModelType.CHAT,
                capabilities=resolve_capabilities(LLMProvider.OPENAI, model.id),
            )
            for model in models.data
            if not is_denylisted(LLMProvider.OPENAI, model.id)
        ]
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
    def __init__(self, model: str, api_key: str, settings: ChatModelSettings) -> None:
        super().__init__(model, settings)
        self._api_key = api_key

    def create(self) -> BaseChatModel:
        settings = self._settings
        capabilities = resolve_capabilities(LLMProvider.OPENAI, self._model)

        # Reasoning models (o-series, gpt-5) reject temperature != 1; they take
        # reasoning_effort instead. Unknown models are treated as non-reasoning.
        is_reasoning = capabilities is not None and bool(
            capabilities.supports_reasoning,
        )
        temperature = None if is_reasoning else settings.temperature
        reasoning_effort = settings.reasoning_level if is_reasoning else None
        # The neutral reasoning vocabulary is minimal/low/medium/high;
        # o-series models only accept low/medium/high ("minimal" is gpt-5+).
        if reasoning_effort == "minimal" and not self._model.lower().startswith(
            "gpt-5",
        ):
            reasoning_effort = "low"

        max_tokens = settings.max_output_tokens
        if capabilities is not None and capabilities.max_output_tokens is not None:
            # Cap to the model's own limit so the system default (sized for
            # Gemini) never exceeds e.g. gpt-4.1's 32768.
            max_tokens = (
                min(max_tokens, capabilities.max_output_tokens)
                if max_tokens is not None
                else capabilities.max_output_tokens
            )

        # None-valued parameters are omitted from API requests by ChatOpenAI.
        return ChatOpenAI(
            model=self._model,
            api_key=SecretStr(self._api_key),
            temperature=temperature,
            reasoning_effort=reasoning_effort,
            max_completion_tokens=max_tokens,
            timeout=settings.timeout,
            max_retries=settings.max_retries,
            # Responses API is required for image content in tool results
            # (read_image); Chat Completions tool messages are text-only.
            use_responses_api=True,
            # Surfaces x-ratelimit-* headers in response_metadata so the
            # AdaptiveRateLimiter can learn this key's true per-model limit.
            include_response_headers=True,
        )

    @staticmethod
    async def list_models(api_key: str) -> list[ModelInfo]:
        return await _list_openai_models(api_key)

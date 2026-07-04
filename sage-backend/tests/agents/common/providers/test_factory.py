from collections.abc import Generator
from types import SimpleNamespace

import pytest
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from agents.common.providers.factory import ModelFactory
from agents.common.providers.rate_limiting import RateLimitFeedbackHandler
from schemas.provider.provider import (
    GoogleProviderConfig,
    OllamaProviderConfig,
    OpenAIProviderConfig,
)

_DEFAULT_SMALL_TIMEOUT = 180
_DEFAULT_LARGE_TIMEOUT = 300
_DEFAULT_GOOGLE_TEMPERATURE = 1.0
_DEFAULT_OLLAMA_NUM_CTX = 32768
_OVERRIDE_TIMEOUT = 900
_CONFIGURED_TIMEOUT = 60
_CONFIGURED_TEMPERATURE = 0.5


def _config_namespace(**overrides: object) -> SimpleNamespace:
    # Duck-typed Config: ModelFactory.configure() only reads attributes.
    values: dict[str, object] = {
        "chat_small_timeout": 180,
        "chat_large_timeout": 300,
        "chat_max_retries": 1,
        "chat_reasoning_level": "low",
        "chat_max_output_tokens": 65536,
        "google_chat_temperature": 1.0,
        "openai_chat_temperature": 0.0,
        "ollama_chat_temperature": 0.0,
        "ollama_num_ctx": 32768,
        "google_rate_limit_rps": 30.0,
        "openai_rate_limit_rps": 10.0,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


@pytest.fixture(autouse=True)
def _reset_factory_state() -> Generator[None]:
    yield
    # configure() also clears the per-credential rate limiter cache.
    ModelFactory.configure(_config_namespace())  # type: ignore[arg-type]


def _google_config(api_key: str = "test-key") -> GoogleProviderConfig:
    return GoogleProviderConfig(
        api_key=api_key,
        chat_model_large="gemini-2.5-pro",
        chat_model_small="gemini-2.5-flash",
    )


def _openai_config(api_key: str = "sk-test") -> OpenAIProviderConfig:
    return OpenAIProviderConfig(
        api_key=api_key,
        chat_model_large="gpt-5",
        chat_model_small="gpt-4o-mini",
    )


def _ollama_config() -> OllamaProviderConfig:
    return OllamaProviderConfig(
        endpoint="http://localhost:11434",
        chat_model_large="qwen3:32b",
        chat_model_small="qwen2.5vl:7b",
    )


class TestCreateChatModel:
    def test_google_gets_size_defaults(self) -> None:
        small = ModelFactory.create_chat_model(config=_google_config(), size="small")
        large = ModelFactory.create_chat_model(config=_google_config(), size="large")

        assert isinstance(small, ChatGoogleGenerativeAI)
        assert isinstance(large, ChatGoogleGenerativeAI)
        assert small.temperature == _DEFAULT_GOOGLE_TEMPERATURE
        assert small.timeout == _DEFAULT_SMALL_TIMEOUT
        assert large.timeout == _DEFAULT_LARGE_TIMEOUT

    def test_call_site_timeout_override(self) -> None:
        model = ModelFactory.create_chat_model(
            config=_google_config(),
            size="large",
            timeout=_OVERRIDE_TIMEOUT,
        )

        assert isinstance(model, ChatGoogleGenerativeAI)
        assert model.timeout == _OVERRIDE_TIMEOUT

    def test_openai_model_creation(self) -> None:
        model = ModelFactory.create_chat_model(config=_openai_config(), size="small")

        assert isinstance(model, ChatOpenAI)
        assert model.temperature == 0.0

    def test_ollama_gets_num_ctx(self) -> None:
        model = ModelFactory.create_chat_model(config=_ollama_config(), size="large")

        assert isinstance(model, ChatOllama)
        assert model.num_ctx == _DEFAULT_OLLAMA_NUM_CTX

    def test_configure_overrides_defaults(self) -> None:
        config = _config_namespace(
            chat_small_timeout=_CONFIGURED_TIMEOUT,
            google_chat_temperature=_CONFIGURED_TEMPERATURE,
        )
        ModelFactory.configure(config)  # type: ignore[arg-type]

        model = ModelFactory.create_chat_model(config=_google_config(), size="small")

        assert isinstance(model, ChatGoogleGenerativeAI)
        assert model.timeout == _CONFIGURED_TIMEOUT
        assert model.temperature == _CONFIGURED_TEMPERATURE


class TestRateLimiters:
    def test_same_credential_and_model_share_limiter(self) -> None:
        first = ModelFactory.create_chat_model(
            config=_google_config("key-a"),
            size="large",
        )
        second = ModelFactory.create_chat_model(
            config=_google_config("key-a"),
            size="large",
        )

        assert first.rate_limiter is not None
        assert first.rate_limiter is second.rate_limiter

    def test_different_models_get_separate_limiters(self) -> None:
        # Provider quotas are per model, so large/small must not share.
        large = ModelFactory.create_chat_model(
            config=_google_config("key-a"),
            size="large",
        )
        small = ModelFactory.create_chat_model(
            config=_google_config("key-a"),
            size="small",
        )

        assert large.rate_limiter is not small.rate_limiter

    def test_limiter_feedback_callback_attached(self) -> None:
        model = ModelFactory.create_chat_model(
            config=_google_config("key-a"),
            size="large",
        )

        callbacks = model.callbacks
        assert isinstance(callbacks, list)
        handler = callbacks[0]
        assert isinstance(handler, RateLimitFeedbackHandler)

    def test_different_credentials_get_separate_limiters(self) -> None:
        first = ModelFactory.create_chat_model(
            config=_google_config("key-a"),
            size="large",
        )
        second = ModelFactory.create_chat_model(
            config=_google_config("key-b"),
            size="large",
        )

        assert first.rate_limiter is not second.rate_limiter

    def test_providers_do_not_share_limiters(self) -> None:
        google = ModelFactory.create_chat_model(
            config=_google_config("same-key"),
            size="large",
        )
        openai = ModelFactory.create_chat_model(
            config=_openai_config("same-key"),
            size="large",
        )

        assert google.rate_limiter is not openai.rate_limiter

    def test_ollama_has_no_limiter(self) -> None:
        model = ModelFactory.create_chat_model(config=_ollama_config(), size="large")

        assert model.rate_limiter is None

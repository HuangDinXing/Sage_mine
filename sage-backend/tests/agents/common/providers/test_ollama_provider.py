import asyncio
from unittest.mock import AsyncMock, MagicMock

from langchain_ollama import ChatOllama

from agents.common.providers.ollama import (
    OllamaChatProvider,
    _fetch_model_capabilities,
)
from agents.common.providers.settings import ChatModelSettings

_ENDPOINT = "http://localhost:11434"
_NUM_CTX = 32768
_NUM_PREDICT = 65536
_SHOW_CONTEXT_LENGTH = 128000


def _settings() -> ChatModelSettings:
    return ChatModelSettings(
        temperature=0.0,
        timeout=300,
        max_retries=1,
        reasoning_level="low",
        max_output_tokens=65536,
        num_ctx=32768,
    )


def _mock_client(show_payload: dict[str, object]) -> AsyncMock:
    response = MagicMock()
    response.raise_for_status = MagicMock()
    response.json = MagicMock(return_value=show_payload)
    client = AsyncMock()
    client.post = AsyncMock(return_value=response)
    return client


class TestOllamaChatProviderCreate:
    def test_num_ctx_and_num_predict_are_mapped(self) -> None:
        provider = OllamaChatProvider(
            "qwen3:32b",
            endpoint=_ENDPOINT,
            settings=_settings(),
        )

        model = provider.create()

        assert isinstance(model, ChatOllama)
        assert model.num_ctx == _NUM_CTX
        assert model.num_predict == _NUM_PREDICT
        assert model.temperature == 0.0
        assert model.base_url == _ENDPOINT


class TestFetchModelCapabilities:
    async def test_parses_capabilities(self) -> None:
        client = _mock_client(
            {
                "capabilities": ["completion", "vision", "tools"],
                "model_info": {"qwen2vl.context_length": 128000},
            },
        )

        caps = await _fetch_model_capabilities(
            _ENDPOINT,
            "qwen2.5vl:7b",
            client,
            asyncio.Semaphore(1),
        )

        assert caps is not None
        assert caps.supports_vision is True
        assert caps.supports_tools is True
        assert caps.supports_reasoning is False
        assert caps.context_window == _SHOW_CONTEXT_LENGTH

    async def test_thinking_capability_maps_to_reasoning(self) -> None:
        client = _mock_client({"capabilities": ["completion", "tools", "thinking"]})

        caps = await _fetch_model_capabilities(
            _ENDPOINT,
            "qwen3:8b",
            client,
            asyncio.Semaphore(1),
        )

        assert caps is not None
        assert caps.supports_reasoning is True
        assert caps.supports_vision is False
        assert caps.context_window is None

    async def test_missing_capabilities_field_returns_unknown(self) -> None:
        # Ollama < 0.6 has no capabilities field; must be unknown, not all-False.
        client = _mock_client({"model_info": {}})

        caps = await _fetch_model_capabilities(
            _ENDPOINT,
            "old-model",
            client,
            asyncio.Semaphore(1),
        )

        assert caps is None

    async def test_show_failure_returns_unknown(self) -> None:
        client = AsyncMock()
        client.post = AsyncMock(side_effect=RuntimeError("boom"))

        caps = await _fetch_model_capabilities(
            _ENDPOINT,
            "any-model",
            client,
            asyncio.Semaphore(1),
        )

        assert caps is None

from agents.common.providers.capabilities import is_denylisted, resolve_capabilities
from schemas.provider.provider import LLMProvider

_GPT_4O_MAX_OUTPUT_TOKENS = 16384


class TestResolveCapabilities:
    def test_gpt_4o_is_vision_tools_no_reasoning(self) -> None:
        caps = resolve_capabilities(LLMProvider.OPENAI, "gpt-4o-2024-11-20")

        assert caps is not None
        assert caps.supports_vision is True
        assert caps.supports_tools is True
        assert caps.supports_reasoning is False
        assert caps.max_output_tokens == _GPT_4O_MAX_OUTPUT_TOKENS

    def test_gpt_5_family_is_reasoning(self) -> None:
        caps = resolve_capabilities(LLMProvider.OPENAI, "gpt-5-mini")

        assert caps is not None
        assert caps.supports_reasoning is True
        assert caps.supports_vision is True

    def test_o3_mini_has_no_vision(self) -> None:
        caps = resolve_capabilities(LLMProvider.OPENAI, "o3-mini")

        assert caps is not None
        assert caps.supports_vision is False
        assert caps.supports_reasoning is True

    def test_chatgpt_4o_latest_has_no_tools(self) -> None:
        caps = resolve_capabilities(LLMProvider.OPENAI, "chatgpt-4o-latest")

        assert caps is not None
        assert caps.supports_tools is False

    def test_unknown_openai_model_returns_none(self) -> None:
        assert resolve_capabilities(LLMProvider.OPENAI, "some-future-model") is None

    def test_google_models_prefix_is_normalized(self) -> None:
        caps = resolve_capabilities(LLMProvider.GOOGLE, "models/gemini-2.5-pro")

        assert caps is not None
        assert caps.supports_vision is True
        assert caps.supports_tools is True
        assert caps.supports_reasoning is True

    def test_unknown_gemini_falls_back_to_family_default(self) -> None:
        caps = resolve_capabilities(LLMProvider.GOOGLE, "models/gemini-9.9-ultra")

        assert caps is not None
        assert caps.supports_vision is True
        assert caps.supports_tools is True

    def test_ollama_has_no_registry(self) -> None:
        assert resolve_capabilities(LLMProvider.OLLAMA, "qwen3:8b") is None


class TestIsDenylisted:
    def test_openai_non_chat_models_are_denylisted(self) -> None:
        for name in (
            "whisper-1",
            "text-embedding-3-small",
            "dall-e-3",
            "tts-1-hd",
            "gpt-4o-realtime-preview",
            "omni-moderation-latest",
        ):
            assert is_denylisted(LLMProvider.OPENAI, name), name

    def test_openai_chat_models_are_not_denylisted(self) -> None:
        for name in ("gpt-4o", "gpt-5", "o3", "gpt-4.1-mini"):
            assert not is_denylisted(LLMProvider.OPENAI, name), name

    def test_google_non_chat_models_are_denylisted(self) -> None:
        for name in (
            "models/text-embedding-004",
            "models/gemini-2.5-flash-preview-tts",
            "models/gemini-2.0-flash-live-001",
            "models/imagen-3.0-generate-002",
        ):
            assert is_denylisted(LLMProvider.GOOGLE, name), name

    def test_google_chat_models_are_not_denylisted(self) -> None:
        for name in ("models/gemini-2.5-pro", "models/gemini-2.0-flash"):
            assert not is_denylisted(LLMProvider.GOOGLE, name), name

    def test_ollama_is_never_denylisted(self) -> None:
        assert not is_denylisted(LLMProvider.OLLAMA, "nomic-embed-text")

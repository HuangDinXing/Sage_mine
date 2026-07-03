from langchain_openai import ChatOpenAI

from agents.common.providers.openai import OpenAIChatProvider
from agents.common.providers.settings import ChatModelSettings

_SYSTEM_MAX_OUTPUT_TOKENS = 65536
_GPT_41_MAX_OUTPUT_TOKENS = 32768


def _settings(
    max_output_tokens: int | None = 65536,
    reasoning_level: str = "low",
) -> ChatModelSettings:
    return ChatModelSettings.model_validate(
        {
            "temperature": 0.0,
            "timeout": 300,
            "max_retries": 1,
            "reasoning_level": reasoning_level,
            "max_output_tokens": max_output_tokens,
        },
    )


class TestOpenAIChatProviderCreate:
    def test_reasoning_model_gets_effort_and_no_temperature(self) -> None:
        provider = OpenAIChatProvider("gpt-5", api_key="sk-test", settings=_settings())

        model = provider.create()

        assert isinstance(model, ChatOpenAI)
        assert model.reasoning_effort == "low"
        # Reasoning models reject temperature != 1; it must not be sent.
        assert model.temperature is None

    def test_standard_model_gets_temperature_and_no_effort(self) -> None:
        provider = OpenAIChatProvider(
            "gpt-4o",
            api_key="sk-test",
            settings=_settings(),
        )

        model = provider.create()

        assert isinstance(model, ChatOpenAI)
        assert model.temperature == 0.0
        assert model.reasoning_effort is None

    def test_max_tokens_is_capped_to_model_limit(self) -> None:
        provider = OpenAIChatProvider(
            "gpt-4.1",
            api_key="sk-test",
            settings=_settings(max_output_tokens=65536),
        )

        model = provider.create()

        assert isinstance(model, ChatOpenAI)
        # gpt-4.1 output cap is 32768; the Gemini-sized default must shrink.
        assert model.max_tokens == _GPT_41_MAX_OUTPUT_TOKENS

    def test_unknown_model_uses_settings_as_is(self) -> None:
        provider = OpenAIChatProvider(
            "some-future-model",
            api_key="sk-test",
            settings=_settings(),
        )

        model = provider.create()

        assert isinstance(model, ChatOpenAI)
        assert model.temperature == 0.0
        assert model.max_tokens == _SYSTEM_MAX_OUTPUT_TOKENS

    def test_minimal_effort_is_clamped_for_o_series(self) -> None:
        provider = OpenAIChatProvider(
            "o3",
            api_key="sk-test",
            settings=_settings(reasoning_level="minimal"),
        )

        model = provider.create()

        assert isinstance(model, ChatOpenAI)
        assert model.reasoning_effort == "low"

    def test_minimal_effort_is_kept_for_gpt_5(self) -> None:
        provider = OpenAIChatProvider(
            "gpt-5",
            api_key="sk-test",
            settings=_settings(reasoning_level="minimal"),
        )

        model = provider.create()

        assert isinstance(model, ChatOpenAI)
        assert model.reasoning_effort == "minimal"

    def test_responses_api_is_enabled(self) -> None:
        provider = OpenAIChatProvider(
            "gpt-4o",
            api_key="sk-test",
            settings=_settings(),
        )

        model = provider.create()

        assert isinstance(model, ChatOpenAI)
        assert model.use_responses_api is True

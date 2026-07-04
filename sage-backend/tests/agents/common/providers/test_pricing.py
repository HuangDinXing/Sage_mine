from agents.common.providers.pricing import resolve_pricing, summarize_usage
from schemas.provider.provider import LLMProvider
from schemas.review_task import ReviewUsage, merge_review_usage
from schemas.review_task.usage import ModelUsage

_MILLION = 1_000_000

# Expected registry values (model_pricing.json), USD per 1M tokens.
_GPT5_INPUT = 1.25
_GPT5_OUTPUT = 10.0
_GPT5_MINI_INPUT = 0.25
_GEMINI_PRO_INPUT = 1.25
_GEMINI_PRO_CACHED = 0.125
_GEMINI_PRO_OUTPUT = 10.0

_INPUT_TOKENS = 1_000_000
_OUTPUT_TOKENS = 100_000
_CACHE_READ_TOKENS = 400_000


class TestResolvePricing:
    def test_known_openai_model(self) -> None:
        pricing = resolve_pricing(LLMProvider.OPENAI, "gpt-5")

        assert pricing is not None
        assert pricing.input == _GPT5_INPUT
        assert pricing.output == _GPT5_OUTPUT

    def test_specific_variant_wins_over_family(self) -> None:
        mini = resolve_pricing(LLMProvider.OPENAI, "gpt-5-mini")

        assert mini is not None
        assert mini.input == _GPT5_MINI_INPUT

    def test_models_prefix_is_stripped(self) -> None:
        pricing = resolve_pricing(LLMProvider.GOOGLE, "models/gemini-2.5-pro")

        assert pricing is not None
        assert pricing.input == _GEMINI_PRO_INPUT

    def test_unknown_model_returns_none(self) -> None:
        assert resolve_pricing(LLMProvider.GOOGLE, "gemini-99-ultra") is None

    def test_ollama_is_free(self) -> None:
        pricing = resolve_pricing(LLMProvider.OLLAMA, "qwen3:32b")

        assert pricing is not None
        assert pricing.input == 0.0
        assert pricing.output == 0.0


class TestSummarizeUsage:
    def test_prices_cache_reads_at_cached_rate(self) -> None:
        usage = summarize_usage(
            LLMProvider.GOOGLE,
            {
                "gemini-2.5-pro": {
                    "input_tokens": _INPUT_TOKENS,
                    "output_tokens": _OUTPUT_TOKENS,
                    "total_tokens": _INPUT_TOKENS + _OUTPUT_TOKENS,
                    "input_token_details": {"cache_read": _CACHE_READ_TOKENS},
                },
            },
        )

        expected = (
            (_INPUT_TOKENS - _CACHE_READ_TOKENS) * _GEMINI_PRO_INPUT
            + _CACHE_READ_TOKENS * _GEMINI_PRO_CACHED
            + _OUTPUT_TOKENS * _GEMINI_PRO_OUTPUT
        ) / _MILLION
        assert usage.input_tokens == _INPUT_TOKENS
        assert usage.output_tokens == _OUTPUT_TOKENS
        assert usage.total_cost_usd == round(expected, 6)
        assert usage.by_model["gemini-2.5-pro"].cache_read_tokens == _CACHE_READ_TOKENS

    def test_unknown_model_yields_none_total_but_keeps_tokens(self) -> None:
        known = {"input_tokens": 100, "output_tokens": 10}
        unknown = {"input_tokens": 50, "output_tokens": 5}

        usage = summarize_usage(
            LLMProvider.GOOGLE,
            {"gemini-2.5-pro": known, "gemini-99-ultra": unknown},
        )

        assert usage.input_tokens == known["input_tokens"] + unknown["input_tokens"]
        assert usage.output_tokens == known["output_tokens"] + unknown["output_tokens"]
        assert usage.total_cost_usd is None
        assert usage.by_model["gemini-2.5-pro"].cost_usd is not None
        assert usage.by_model["gemini-99-ultra"].cost_usd is None

    def test_empty_usage_has_no_cost_claim(self) -> None:
        usage = summarize_usage(LLMProvider.OPENAI, {})

        assert usage.input_tokens == 0
        assert usage.total_cost_usd is None

    def test_missing_provider_prices_nothing(self) -> None:
        tokens = {"input_tokens": 100, "output_tokens": 10}

        usage = summarize_usage(None, {"gpt-5": tokens})

        assert usage.total_cost_usd is None
        assert usage.input_tokens == tokens["input_tokens"]


class TestMergeReviewUsage:
    def test_none_baseline_returns_new(self) -> None:
        new = ReviewUsage(input_tokens=10, output_tokens=2, total_cost_usd=0.5)

        assert merge_review_usage(None, new) is new

    def test_accumulates_tokens_and_costs_per_model(self) -> None:
        base = ReviewUsage(
            input_tokens=100,
            output_tokens=10,
            total_cost_usd=1.0,
            by_model={"gpt-5": ModelUsage(input_tokens=100, cost_usd=1.0)},
        )
        new = ReviewUsage(
            input_tokens=50,
            output_tokens=5,
            total_cost_usd=0.25,
            by_model={
                "gpt-5": ModelUsage(input_tokens=30, cost_usd=0.15),
                "gpt-5-mini": ModelUsage(input_tokens=20, cost_usd=0.1),
            },
        )

        merged = merge_review_usage(base, new)

        base_gpt5 = base.by_model["gpt-5"]
        new_gpt5 = new.by_model["gpt-5"]
        assert merged.input_tokens == base.input_tokens + new.input_tokens
        assert merged.output_tokens == base.output_tokens + new.output_tokens
        assert merged.total_cost_usd is not None
        assert base.total_cost_usd is not None
        assert new.total_cost_usd is not None
        assert merged.total_cost_usd == base.total_cost_usd + new.total_cost_usd
        merged_gpt5 = merged.by_model["gpt-5"]
        assert merged_gpt5.input_tokens == base_gpt5.input_tokens + new_gpt5.input_tokens
        assert base_gpt5.cost_usd is not None
        assert new_gpt5.cost_usd is not None
        assert merged_gpt5.cost_usd == base_gpt5.cost_usd + new_gpt5.cost_usd
        assert merged.by_model["gpt-5-mini"] == new.by_model["gpt-5-mini"]

    def test_unknown_cost_poisons_total(self) -> None:
        base = ReviewUsage(input_tokens=100, total_cost_usd=None)
        new = ReviewUsage(input_tokens=50, total_cost_usd=0.5)

        merged = merge_review_usage(base, new)

        assert merged.input_tokens == base.input_tokens + new.input_tokens
        assert merged.total_cost_usd is None

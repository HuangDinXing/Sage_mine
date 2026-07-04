from uuid import uuid4

from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, LLMResult

from agents.providers.rate_limiting import (
    AdaptiveRateLimiter,
    RateLimitFeedbackHandler,
    is_quota_exhausted_error,
    is_rate_limit_error,
)

_OPENAI_INSUFFICIENT_QUOTA_MSG = (
    "Error code: 429 - You exceeded your current quota, please check your "
    "plan and billing details. 'type': 'insufficient_quota'"
)
_GOOGLE_DAILY_QUOTA_MSG = (
    "429 RESOURCE_EXHAUSTED: You exceeded your current quota. "
    "'quotaId': 'GenerateRequestsPerDayPerProjectPerModel'"
)
_GOOGLE_PER_MINUTE_QUOTA_MSG = (
    "429 RESOURCE_EXHAUSTED: You exceeded your current quota, please check "
    "your plan and billing details. "
    "'quotaId': 'GenerateRequestsPerMinutePerProjectPerModel', "
    "'retryDelay': '17s'"
)

_MIN_RPS = 1.0 / 60.0
_SAFETY_FACTOR = 0.8
_INITIAL_RPS = 10.0
_HALVED_RPS = _INITIAL_RPS * 0.5
_QUARTERED_RPS = _INITIAL_RPS * 0.25


def _result_with_headers(headers: dict[str, str] | None) -> LLMResult:
    metadata = {"headers": headers} if headers is not None else {}
    message = AIMessage(content="ok", response_metadata=metadata)
    return LLMResult(generations=[[ChatGeneration(message=message)]])


class _FakeHTTPError(Exception):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        if status_code is not None:
            self.status_code = status_code


def _force_past_cooldown(limiter: AdaptiveRateLimiter) -> None:
    limiter._last_decrease = float("-inf")  # noqa: SLF001


def _force_quiet_period(limiter: AdaptiveRateLimiter) -> None:
    limiter._last_rate_limit = float("-inf")  # noqa: SLF001


class TestAdaptiveRateLimiter:
    def test_rate_limit_halves_rps(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)

        limiter.on_rate_limit()

        assert limiter.requests_per_second == _HALVED_RPS
        assert limiter.max_bucket_size == _HALVED_RPS

    def test_rate_limit_floors_at_min_rps(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_MIN_RPS)

        limiter.on_rate_limit()

        assert limiter.requests_per_second == _MIN_RPS

    def test_429_burst_within_cooldown_halves_only_once(self) -> None:
        # Parallel rule checks and retry layers report the same congestion
        # event many times; only the first report may decrease the rate.
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)

        limiter.on_rate_limit()
        limiter.on_rate_limit()
        limiter.on_rate_limit()

        assert limiter.requests_per_second == _HALVED_RPS

    def test_429_after_cooldown_halves_again(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)

        limiter.on_rate_limit()
        _force_past_cooldown(limiter)
        limiter.on_rate_limit()

        assert limiter.requests_per_second == _QUARTERED_RPS

    def test_retry_delay_drains_bucket_for_that_duration(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        limiter.available_tokens = 5.0

        limiter.on_rate_limit(retry_delay=4.0)

        # The delay becomes a token deficit sized so the next token is
        # available in exactly 4 seconds at the halved rate.
        assert limiter.available_tokens == 1.0 - _HALVED_RPS * 4.0

    def test_known_limit_pins_rate_with_safety_margin(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)

        limiter.set_known_limit_rpm(300.0)

        assert limiter.requests_per_second == 300.0 / 60.0 * _SAFETY_FACTOR

    def test_known_limit_does_not_override_active_backoff(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        limiter.set_known_limit_rpm(300.0)
        limiter.on_rate_limit()
        backed_off = limiter.requests_per_second

        limiter.set_known_limit_rpm(300.0)

        assert limiter.requests_per_second == backed_off

    def test_success_within_quiet_period_does_not_recover(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        limiter.on_rate_limit()

        limiter.on_success()

        assert limiter.requests_per_second == _HALVED_RPS

    def test_success_after_quiet_period_doubles_toward_target(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        limiter.on_rate_limit()
        _force_past_cooldown(limiter)
        limiter.on_rate_limit()

        _force_quiet_period(limiter)
        limiter.on_success()
        assert limiter.requests_per_second == _HALVED_RPS

        # The doubling itself counts as activity; the next one needs a
        # fresh quiet period.
        limiter.on_success()
        assert limiter.requests_per_second == _HALVED_RPS

        _force_quiet_period(limiter)
        limiter.on_success()
        assert limiter.requests_per_second == _INITIAL_RPS

    def test_recovery_caps_at_learned_limit(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        limiter.set_known_limit_rpm(300.0)  # 4 rps effective
        limiter.on_rate_limit()

        _force_quiet_period(limiter)
        limiter.on_success()

        assert limiter.requests_per_second == 300.0 / 60.0 * _SAFETY_FACTOR


class TestIsRateLimitError:
    def test_detects_status_code_attribute(self) -> None:
        assert is_rate_limit_error(_FakeHTTPError("boom", status_code=429))

    def test_detects_message_markers(self) -> None:
        assert is_rate_limit_error(Exception("429 RESOURCE_EXHAUSTED"))

    def test_walks_cause_chain(self) -> None:
        wrapper = RuntimeError("model call failed")
        wrapper.__cause__ = _FakeHTTPError("boom", status_code=429)

        assert is_rate_limit_error(wrapper)

    def test_rejects_unrelated_error(self) -> None:
        assert not is_rate_limit_error(ValueError("bad input"))

    def test_per_minute_quota_with_billing_prose_is_waitable(self) -> None:
        # Gemini's retryable per-minute 429 also says "check your plan and
        # billing details"; it must stay classified as waitable.
        assert is_rate_limit_error(
            _FakeHTTPError(_GOOGLE_PER_MINUTE_QUOTA_MSG, status_code=429),
        )

    def test_insufficient_quota_is_not_waitable(self) -> None:
        assert not is_rate_limit_error(
            _FakeHTTPError(_OPENAI_INSUFFICIENT_QUOTA_MSG, status_code=429),
        )

    def test_daily_quota_is_not_waitable(self) -> None:
        assert not is_rate_limit_error(
            _FakeHTTPError(_GOOGLE_DAILY_QUOTA_MSG, status_code=429),
        )


class TestIsQuotaExhaustedError:
    def test_detects_openai_insufficient_quota(self) -> None:
        assert is_quota_exhausted_error(
            _FakeHTTPError(_OPENAI_INSUFFICIENT_QUOTA_MSG, status_code=429),
        )

    def test_detects_openai_billing_hard_limit(self) -> None:
        assert is_quota_exhausted_error(
            _FakeHTTPError("billing_hard_limit_reached", status_code=429),
        )

    def test_detects_google_daily_quota_id(self) -> None:
        assert is_quota_exhausted_error(
            _FakeHTTPError(_GOOGLE_DAILY_QUOTA_MSG, status_code=429),
        )

    def test_walks_cause_chain(self) -> None:
        wrapper = RuntimeError("model call failed")
        wrapper.__cause__ = _FakeHTTPError(
            _OPENAI_INSUFFICIENT_QUOTA_MSG,
            status_code=429,
        )

        assert is_quota_exhausted_error(wrapper)

    def test_rejects_per_minute_quota(self) -> None:
        assert not is_quota_exhausted_error(
            _FakeHTTPError(_GOOGLE_PER_MINUTE_QUOTA_MSG, status_code=429),
        )

    def test_rejects_plain_rate_limit(self) -> None:
        assert not is_quota_exhausted_error(
            _FakeHTTPError("Rate limit reached. Please try again in 20s."),
        )


class TestRateLimitFeedbackHandler:
    def test_learns_limit_from_openai_headers(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        handler = RateLimitFeedbackHandler(limiter)

        handler.on_llm_end(
            _result_with_headers({"x-ratelimit-limit-requests": "300"}),
            run_id=uuid4(),
        )

        assert limiter.requests_per_second == 300.0 / 60.0 * _SAFETY_FACTOR

    def test_response_without_headers_is_harmless(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        handler = RateLimitFeedbackHandler(limiter)

        handler.on_llm_end(_result_with_headers(None), run_id=uuid4())

        assert limiter.requests_per_second == _INITIAL_RPS

    def test_429_by_status_code_triggers_backoff(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        handler = RateLimitFeedbackHandler(limiter)

        handler.on_llm_error(
            _FakeHTTPError("boom", status_code=429),
            run_id=uuid4(),
        )

        assert limiter.requests_per_second == _HALVED_RPS

    def test_gemini_resource_exhausted_with_retry_delay(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        handler = RateLimitFeedbackHandler(limiter)

        handler.on_llm_error(
            _FakeHTTPError(
                "429 RESOURCE_EXHAUSTED: quota exceeded. "
                "{'@type': 'type.googleapis.com/google.rpc.RetryInfo', "
                "'retryDelay': '17s'}",
            ),
            run_id=uuid4(),
        )

        assert limiter.requests_per_second == _HALVED_RPS
        assert limiter.available_tokens == 1.0 - _HALVED_RPS * 17.0

    def test_openai_prose_retry_delay_is_parsed(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        handler = RateLimitFeedbackHandler(limiter)

        handler.on_llm_error(
            _FakeHTTPError(
                "Rate limit reached for gpt-5. Please try again in 20s.",
                status_code=429,
            ),
            run_id=uuid4(),
        )

        assert limiter.available_tokens == 1.0 - _HALVED_RPS * 20.0

    def test_unrelated_error_leaves_rate_untouched(self) -> None:
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        handler = RateLimitFeedbackHandler(limiter)

        handler.on_llm_error(ValueError("bad request"), run_id=uuid4())

        assert limiter.requests_per_second == _INITIAL_RPS

    def test_exhausted_quota_does_not_back_off(self) -> None:
        # Pacing cannot fix billing; the limiter must not slow down for it.
        limiter = AdaptiveRateLimiter(requests_per_second=_INITIAL_RPS)
        handler = RateLimitFeedbackHandler(limiter)

        handler.on_llm_error(
            _FakeHTTPError(_OPENAI_INSUFFICIENT_QUOTA_MSG, status_code=429),
            run_id=uuid4(),
        )

        assert limiter.requests_per_second == _INITIAL_RPS

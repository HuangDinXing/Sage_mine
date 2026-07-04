from __future__ import annotations

import re
import threading
import time
from typing import TYPE_CHECKING, Any

import structlog
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.rate_limiters import InMemoryRateLimiter

if TYPE_CHECKING:
    from uuid import UUID

    from langchain_core.outputs import LLMResult

logger = structlog.get_logger()

# Fraction of a provider-reported limit we actually use, leaving headroom
# for clock skew and requests from outside this process sharing the quota.
_SAFETY_FACTOR = 0.8
# Never throttle below 1 request per minute so runs degrade instead of stall.
_MIN_RPS = 1.0 / 60.0
_DECREASE_FACTOR = 0.5
# One halving per congestion event: parallel rule checks and retry layers
# report the same 429 burst many times, which must not compound.
_DECREASE_COOLDOWN_SECONDS = 10.0
# After this long without a 429, double the rate (capped at the configured
# or header-learned limit) so a backed-off limiter doesn't stay slow forever.
_QUIET_PERIOD_SECONDS = 600.0
# Ignore absurd server-suggested delays (e.g. daily-quota resets hours away).
_MAX_RETRY_DELAY_SECONDS = 120.0

_OPENAI_LIMIT_HEADER = "x-ratelimit-limit-requests"

_HTTP_TOO_MANY_REQUESTS = 429

# Provider SDKs may wrap the HTTP error; walk a few causes before giving up.
_MAX_CAUSE_DEPTH = 3

_RATE_LIMIT_MARKERS = (
    "rate limit",
    "ratelimit",
    "resource_exhausted",
    "resource exhausted",
    "too many requests",
    "quota",
)

# Quota exhaustion that no wait will fix: billing caps and daily quotas.
# Markers must be high-precision — a false positive here fails a recoverable
# call immediately, which is worse than a false negative's pointless wait.
# Notably "billing"/"check your plan" are NOT safe markers: Gemini's
# retryable per-minute 429 message contains them too.
_EXHAUSTED_QUOTA_MARKERS = (
    # OpenAI error codes: no credit / monthly billing cap reached.
    "insufficient_quota",
    "billing_hard_limit_reached",
    # Google daily-quota ids read like GenerateRequestsPerDayPerProjectPerModel;
    # retryable per-minute ids say PerMinute instead.
    "perday",
)

_RETRY_DELAY_PATTERNS = (
    # Gemini RetryInfo detail: "'retryDelay': '17s'"
    re.compile(r"retryDelay['\"]?\s*[:=]\s*['\"]?(\d+(?:\.\d+)?)\s*s", re.IGNORECASE),
    # Prose forms: "Please try again in 20s", "retry in 17.6 seconds"
    re.compile(
        r"(?:retry|try again)\s+(?:in|after)\s+(\d+(?:\.\d+)?)\s*s",
        re.IGNORECASE,
    ),
)


class AdaptiveRateLimiter(InMemoryRateLimiter):
    """Token-bucket limiter whose rate adapts to provider feedback at runtime.

    ``InMemoryRateLimiter`` reads ``requests_per_second`` on every consume,
    so adjusting it live retunes all models sharing this limiter. The
    limiter's only job is pacing — persistent 429s are *waited out* by the
    rate-limit retry middleware, not treated as failures — so the policy
    here stays deliberately small:

    - ``set_known_limit_rpm``: authoritative per-model RPM read from
      response headers (OpenAI ``x-ratelimit-limit-requests``); pins the
      rate to ``limit * safety``.
    - 429 feedback: halve the rate (at most once per cooldown window) and
      honor the server-suggested retry delay as a token-bucket deficit.
    - Quiet-period recovery: after a stretch without 429s, double the rate,
      capped at the configured or learned limit.
    """

    def __init__(
        self,
        *,
        requests_per_second: float,
        check_every_n_seconds: float = 0.05,
    ) -> None:
        super().__init__(
            requests_per_second=requests_per_second,
            check_every_n_seconds=check_every_n_seconds,
            max_bucket_size=max(1.0, requests_per_second),
        )
        self._initial_rps = requests_per_second
        self._known_limit_rps: float | None = None
        self._last_rate_limit = float("-inf")
        self._last_decrease = float("-inf")
        # Serializes adjustments; readers in _consume see atomic float reads.
        self._adjust_lock = threading.Lock()

    def _set_rps(self, rps: float) -> None:
        self.requests_per_second = rps
        self.max_bucket_size = max(1.0, rps)

    def _target_rps(self) -> float:
        return (
            self._known_limit_rps
            if self._known_limit_rps is not None
            else self._initial_rps
        )

    def set_known_limit_rpm(self, rpm: float) -> None:
        """Pin the rate to an authoritative provider-reported RPM."""
        if rpm <= 0:
            return
        target = max(_MIN_RPS, rpm / 60.0 * _SAFETY_FACTOR)
        with self._adjust_lock:
            if self._known_limit_rps == target:
                return
            first_learn = self._known_limit_rps is None
            self._known_limit_rps = target
            # On first learn, jump straight to the true rate in either
            # direction; afterwards only clamp down, so an active backoff
            # is not overridden.
            if first_learn or self.requests_per_second > target:
                self._set_rps(target)
        logger.info(
            "rate_limit_learned",
            reported_rpm=rpm,
            effective_rps=round(target, 4),
        )

    def on_rate_limit(self, retry_delay: float | None = None) -> None:
        """Halve the rate (once per cooldown) and apply the server's delay."""
        now = time.monotonic()
        with self._adjust_lock:
            self._last_rate_limit = now
            new_rps = self.requests_per_second
            if now - self._last_decrease >= _DECREASE_COOLDOWN_SECONDS:
                self._last_decrease = now
                new_rps = max(_MIN_RPS, new_rps * _DECREASE_FACTOR)
                self._set_rps(new_rps)
        with self._consume_lock:
            # Drain burst credit; a negative balance makes the next token
            # become available in exactly retry_delay seconds.
            penalty = 0.0 if retry_delay is None else new_rps * retry_delay
            self.available_tokens = min(self.available_tokens, 1.0 - penalty, 0.0)
        logger.warning(
            "rate_limit_backoff",
            effective_rps=round(new_rps, 4),
            retry_delay=retry_delay,
        )

    def on_success(self) -> None:
        """Double the rate after a quiet period, capped at the target."""
        target = self._target_rps()
        if self.requests_per_second >= target:
            return
        now = time.monotonic()
        with self._adjust_lock:
            if now - self._last_rate_limit < _QUIET_PERIOD_SECONDS:
                return
            # Counts as activity: the next doubling needs a fresh quiet period.
            self._last_rate_limit = now
            new_rps = min(target, self.requests_per_second * 2)
            self._set_rps(new_rps)
        logger.info("rate_limit_recovered", effective_rps=round(new_rps, 4))


def is_quota_exhausted_error(error: BaseException) -> bool:
    """True if the error (or a wrapped cause) is quota exhaustion no wait fixes.

    These arrive as 429s but mean "out of credit" or "daily cap reached",
    not "slow down": retrying wastes minutes per model call, so they are
    excluded from rate-limit handling and should fail fast instead.
    """
    current: BaseException | None = error
    for _ in range(_MAX_CAUSE_DEPTH):
        if current is None:
            return False
        text = str(current).lower()
        if any(marker in text for marker in _EXHAUSTED_QUOTA_MARKERS):
            return True
        current = current.__cause__ or current.__context__
    return False


def is_rate_limit_error(error: BaseException) -> bool:
    """True if the error (or a wrapped cause) is a *waitable* provider rate
    limit; quota exhaustion (billing, daily caps) is deliberately excluded."""
    if is_quota_exhausted_error(error):
        return False
    current: BaseException | None = error
    for _ in range(_MAX_CAUSE_DEPTH):
        if current is None:
            return False
        for attr in ("status_code", "code"):
            if getattr(current, attr, None) == _HTTP_TOO_MANY_REQUESTS:
                return True
        response = getattr(current, "response", None)
        if getattr(response, "status_code", None) == _HTTP_TOO_MANY_REQUESTS:
            return True
        text = str(current).lower()
        if any(marker in text for marker in _RATE_LIMIT_MARKERS):
            return True
        current = current.__cause__ or current.__context__
    return False


def _extract_limit_rpm(response: LLMResult) -> float | None:
    """Read the per-model RPM from response headers, if the provider sent it.

    Requires ``include_response_headers=True`` on ``ChatOpenAI``; Gemini
    responses carry no such headers, so this returns None for them.
    """
    for generations in response.generations:
        for generation in generations:
            message = getattr(generation, "message", None)
            metadata = getattr(message, "response_metadata", None)
            if not isinstance(metadata, dict):
                continue
            headers = metadata.get("headers")
            if headers is None or not hasattr(headers, "get"):
                continue
            try:
                value = float(headers.get(_OPENAI_LIMIT_HEADER))
            except (TypeError, ValueError):
                continue
            if value > 0:
                return value
    return None


def _extract_retry_delay(error: BaseException) -> float | None:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)
    if headers is not None and hasattr(headers, "get"):
        try:
            delay = float(headers.get("retry-after"))
        except (TypeError, ValueError):
            delay = None
        if delay is not None and delay > 0:
            return min(delay, _MAX_RETRY_DELAY_SECONDS)

    text = str(error)
    for pattern in _RETRY_DELAY_PATTERNS:
        match = pattern.search(text)
        if match:
            return min(float(match.group(1)), _MAX_RETRY_DELAY_SECONDS)
    return None


class RateLimitFeedbackHandler(BaseCallbackHandler):
    """Feeds per-call outcomes back into an AdaptiveRateLimiter.

    Sync handler on purpose: it runs inline in both sync and async
    invocation paths, and the work is a few float updates. Errors are
    only inspected after the SDK's own retries are exhausted.
    """

    def __init__(self, limiter: AdaptiveRateLimiter) -> None:
        self._limiter = limiter

    def on_llm_end(
        self,
        response: LLMResult,
        *,
        run_id: UUID,  # noqa: ARG002
        parent_run_id: UUID | None = None,  # noqa: ARG002
        **kwargs: Any,  # noqa: ARG002
    ) -> None:
        rpm = _extract_limit_rpm(response)
        if rpm is not None:
            self._limiter.set_known_limit_rpm(rpm)
        self._limiter.on_success()

    def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,  # noqa: ARG002
        parent_run_id: UUID | None = None,  # noqa: ARG002
        **kwargs: Any,  # noqa: ARG002
    ) -> None:
        if not is_rate_limit_error(error):
            return
        self._limiter.on_rate_limit(_extract_retry_delay(error))

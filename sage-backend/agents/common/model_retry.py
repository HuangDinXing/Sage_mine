"""Retry policies for LLM provider failures, split by failure semantics.

Provider SDKs already retry at the HTTP layer; these add one more layer at
the model-call level so a failure does not discard the agent's accumulated
progress — only the failed model call is retried, conversation state stays
intact. Two policies with different meanings:

- Transient (5xx, transport): the provider is briefly broken. A few quick
  retries; if it stays broken, fail fast so the run can degrade.
- Rate limit (429): the provider is fine, we are over quota. "Failing" here
  would throw away a recoverable analysis, so this policy waits the quota
  window out with long, generous delays. Each retry also re-enters the
  shared AdaptiveRateLimiter, which spaces requests by the server-suggested
  retryDelay. The orchestrator's rule timeout stays the hard upper bound.
"""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

import httpx

from agents.common.providers.rate_limiting import is_rate_limit_error

if TYPE_CHECKING:
    from langchain.agents.middleware import ModelRetryMiddleware

_HTTP_SERVER_ERROR_MIN = 500

_MAX_CAUSE_DEPTH = 3


def provider_status_code(exc: BaseException) -> int | None:
    """HTTP status carried by a provider SDK error, if any.

    google-genai APIError exposes `code`; openai/anthropic APIStatusError
    expose `status_code`. Attribute-based so no provider SDK import is
    required.
    """
    for attr in ("code", "status_code"):
        value = getattr(exc, attr, None)
        if isinstance(value, int):
            return value
    return None


def is_transient_provider_error(exc: Exception) -> bool:
    """True for errors worth quick retries: provider 5xx, transport failures.

    Rate limits (429) are deliberately excluded — they mean "wait", not
    "broken", and are handled by the rate-limit retry middleware instead.
    """
    current: BaseException | None = exc
    for _ in range(_MAX_CAUSE_DEPTH):
        if current is None:
            return False

        if isinstance(current, (httpx.TransportError, TimeoutError)):
            return True

        code = provider_status_code(current)
        if code is not None:
            return code >= _HTTP_SERVER_ERROR_MIN

        current = current.__cause__ or current.__context__

    return False


def create_model_retry_middleware() -> ModelRetryMiddleware:
    """Transient-failure retries: 3 attempts, 2s/6s/18s backoff.

    `on_failure="error"` re-raises after the retries are exhausted so the
    caller's error classification (e.g. `create_error_response`) still runs.
    """
    from langchain.agents.middleware import ModelRetryMiddleware  # noqa: PLC0415

    return ModelRetryMiddleware(
        max_retries=3,
        retry_on=is_transient_provider_error,
        on_failure="error",
        initial_delay=2.0,
        backoff_factor=3.0,
        max_delay=30.0,
    )


@lru_cache(maxsize=1)
def _rate_limit_retry_middleware_class() -> type[ModelRetryMiddleware]:
    from langchain.agents.middleware import ModelRetryMiddleware  # noqa: PLC0415

    class RateLimitRetryMiddleware(ModelRetryMiddleware):
        """Subclass purely for its distinct middleware `name`: create_agent
        rejects duplicate names, and the agent already carries a
        ModelRetryMiddleware instance for transient errors.
        """

    return RateLimitRetryMiddleware


def create_rate_limit_retry_middleware() -> ModelRetryMiddleware:
    """Rate-limit retries: wait out the quota window instead of failing.

    Delays reach ~9 minutes total (5s doubling to a 60s cap), sized to
    outlast per-minute quota windows while staying inside the rule
    timeout, which cancels the wait if the quota never frees up.
    """
    return _rate_limit_retry_middleware_class()(
        max_retries=12,
        retry_on=is_rate_limit_error,
        on_failure="error",
        initial_delay=5.0,
        backoff_factor=2.0,
        max_delay=60.0,
    )

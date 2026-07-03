"""Retry policy for transient LLM provider failures.

Provider SDKs already retry at the HTTP layer; this adds one more layer at the
model-call level so a temporary outage (e.g. a string of Gemini 504s) does not
discard the agent's accumulated progress — only the failed model call is
retried, the conversation state stays intact.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx

if TYPE_CHECKING:
    from langchain.agents.middleware import ModelRetryMiddleware

_HTTP_RATE_LIMIT = 429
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
    """True for errors worth retrying: provider 5xx, 429, transport failures."""
    current: BaseException | None = exc
    for _ in range(_MAX_CAUSE_DEPTH):
        if current is None:
            return False

        if isinstance(current, (httpx.TransportError, TimeoutError)):
            return True

        code = provider_status_code(current)
        if code is not None:
            return code == _HTTP_RATE_LIMIT or code >= _HTTP_SERVER_ERROR_MIN

        # Chase wrapped exceptions (e.g. ChatGoogleGenerativeAIError).
        current = current.__cause__ or current.__context__

    return False


def create_model_retry_middleware() -> ModelRetryMiddleware:
    """Configured retry middleware: 3 attempts, 2s/6s/18s backoff.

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

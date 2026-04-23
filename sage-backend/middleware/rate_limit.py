"""Rate limiting configuration using slowapi."""

from __future__ import annotations

from typing import TYPE_CHECKING

from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from starlette.responses import JSONResponse

from schemas.base import APIResponse

if TYPE_CHECKING:
    from fastapi import FastAPI
    from starlette.requests import Request


def _get_client_ip(request: Request) -> str:
    """
    Get client IP address.

    Considers reverse proxy scenarios by checking X-Forwarded-For header first.
    """
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # Get the first IP (original client)
        return forwarded.split(",")[0].strip()
    return get_remote_address(request)


# Create global limiter instance
limiter = Limiter(key_func=_get_client_ip)


async def rate_limit_exceeded_handler(
    _request: Request,
    exc: RateLimitExceeded,
) -> JSONResponse:
    """
    Handle rate limit exceeded errors.

    Returns a unified APIResponse format error message.
    """
    error_response = APIResponse.error(
        message=f"Too many requests. Please try again later. Limit: {exc.detail}",
        data={"retry_after": exc.detail},
    )

    return JSONResponse(
        status_code=429,
        content=error_response.model_dump(),
        headers={"Retry-After": "60"},
    )


def setup_rate_limiting(app: FastAPI, default_limit: str = "100/minute") -> None:
    """
    Setup rate limiting for the application.

    Args:
        app: FastAPI application instance
        default_limit: Default rate limit (e.g., "100/minute")
    """
    limiter.default_limits = [default_limit]  # type: ignore[attr-defined]

    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)  # type: ignore[arg-type]

"""ASGI middleware for request logging with automatic context binding.

Binds request context (request_id, method, path, client_ip) to all logs within
the request scope, logs request completion with timing, and adds tracking headers.

Usage:
    from middleware.logging_middleware import RequestLoggingMiddleware

    app.add_middleware(RequestLoggingMiddleware)
"""

import time
import uuid
from collections.abc import Awaitable, Callable
from typing import ClassVar

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from utils.logging_config import get_logger

logger = get_logger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """ASGI middleware that binds request context to logs and tracks request timing.

    Automatically binds request_id, method, path, and client_ip to all logs within
    the request scope. Logs request completion with status code and duration, and
    adds X-Request-ID and X-Process-Time headers to responses.
    """

    # Paths to exclude from logging (health checks, etc.)
    EXCLUDED_PATHS: ClassVar[frozenset[str]] = frozenset({"/health"})

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Process request with context binding, timing, and logging.

        Binds request context to current scope, measures request duration, logs
        completion/errors, and adds tracking headers (X-Request-ID, X-Process-Time)
        to the response.
        """
        if request.url.path in self.EXCLUDED_PATHS:
            return await call_next(request)

        request_id = str(uuid.uuid4())
        client_ip = self._extract_client_ip(request)

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            client_ip=client_ip,
        )

        start_time = time.perf_counter()
        response = None

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.exception("request_failed", duration_ms=round(duration_ms, 2))
            raise
        finally:
            if response is not None:
                duration_ms = (time.perf_counter() - start_time) * 1000
                logger.info(
                    "request_completed",
                    status_code=response.status_code,
                    duration_ms=round(duration_ms, 2),
                )
                response.headers["X-Request-ID"] = request_id
                response.headers["X-Process-Time"] = f"{duration_ms:.2f}ms"

            structlog.contextvars.clear_contextvars()

        return response

    def _extract_client_ip(self, request: Request) -> str:
        """Extract client IP with priority: X-Forwarded-For > request.client > 'unknown'."""
        forwarded_for = request.headers.get("X-Forwarded-For", "")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
            if client_ip:
                return client_ip

        if request.client:
            return request.client.host

        return "unknown"

"""Request logging middleware for observability."""

import time
from collections.abc import Awaitable, Callable
from typing import ClassVar

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from utils.logger import get_logger

logger = get_logger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Request logging middleware.

    Logs method, path, status code, and processing time for each request.
    """

    # Paths to exclude from logging (reduce noise from health checks)
    EXCLUDED_PATHS: ClassVar[frozenset[str]] = frozenset({"/health"})

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        # Skip logging for health check endpoints
        if request.url.path in self.EXCLUDED_PATHS:
            return await call_next(request)

        start_time = time.perf_counter()

        # Process request
        response = await call_next(request)

        # Calculate processing time
        process_time = (time.perf_counter() - start_time) * 1000  # Convert to ms

        # Get client IP (consider proxy headers)
        client_ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        if not client_ip and request.client:
            client_ip = request.client.host
        client_ip = client_ip or "unknown"

        # Log request info
        logger.info(
            "method=%s path=%s status=%d duration=%.2fms ip=%s",
            request.method,
            request.url.path,
            response.status_code,
            process_time,
            client_ip,
        )

        # Add processing time to response header
        response.headers["X-Process-Time"] = f"{process_time:.2f}ms"

        return response

"""Health check endpoint for monitoring."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthStatus(BaseModel):
    status: str
    version: str


@router.get(
    "/health",
    response_model=HealthStatus,
    summary="Basic health check",
    description="Returns OK if the service is running. Used for liveness probes.",
)
async def health_check(request: Request) -> HealthStatus:
    return HealthStatus(status="ok", version=request.app.version)

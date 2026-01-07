"""Health check endpoint for monitoring."""

from fastapi import APIRouter, status
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthStatus(BaseModel):
    status: str
    version: str


@router.get(
    "/health",
    response_model=HealthStatus,
    status_code=status.HTTP_200_OK,
    summary="Basic health check",
    description="Returns OK if the service is running. Used for liveness probes.",
)
async def health_check() -> HealthStatus:
    return HealthStatus(status="ok", version="1.0.0")

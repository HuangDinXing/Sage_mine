"""This module contains all the API route definitions."""

from . import (
    agent_router,
    auth_router,
    conversation_router,
    health_router,
    image_router,
    models_router,
    system_router,
    thesis_analysis_router,
    thesis_export_router,
    thesis_router,
    user_affiliation_router,
    user_config_router,
)

__all__ = [
    "agent_router",
    "auth_router",
    "conversation_router",
    "health_router",
    "image_router",
    "models_router",
    "system_router",
    "thesis_analysis_router",
    "thesis_export_router",
    "thesis_router",
    "user_affiliation_router",
    "user_config_router",
]

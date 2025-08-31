"""
Routers module for the Ask My Thesis API.

This module contains all the API route definitions.
"""

from . import (
    agent_router,
    auth_router,
    conversation_router,
    image_router,
    system_router,
    thesis_router,
)

__all__ = [
    "agent_router",
    "auth_router",
    "conversation_router",
    "image_router",
    "system_router",
    "thesis_router",
]

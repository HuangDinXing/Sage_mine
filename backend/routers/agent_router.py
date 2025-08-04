"""
WebSocket Agent Router for JSON-RPC 2.0 communication.

This router provides WebSocket endpoints for real-time agent communication
using JSON-RPC 2.0 protocol with global method registry and dependency injection.
"""

import asyncio
import logging
from typing import Any, Dict, Optional
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from agents.agent import Chatbot
from containers import ApplicationContainer
from db_config import async_engine
from models.base import Response
from services.conversation_service import ConversationService
from services.thesis_service import ThesisService

logger = logging.getLogger("routers.agent_router")

container = ApplicationContainer()
method_registry = container.method_registry()


class ChatRequest(BaseModel):
    message: str
    conversation_id: str
    thesis_id: str
    client_id: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    conversation: Dict[str, Any]
    timestamp: float
    client_id: Optional[str] = None


class PingResponse(BaseModel):
    status: str
    timestamp: float
    server: str


@method_registry.register(
    "chat",
    description="Send a message to the chatbot agent with thesis context and get response",
    response_model=ChatResponse,
    tags=["agent", "chat"],
    prefix="agent",
)
@inject
async def chat(
    message: str,
    conversation_id: str,
    thesis_id: str,
    chatbot_agent: Chatbot = Provide[ApplicationContainer.chatbot_agent],
    conversation_service: ConversationService = Provide[
        ApplicationContainer.conversation_service
    ],
    thesis_service: ThesisService = Provide[ApplicationContainer.thesis_service],
    context: Optional[Dict] = None,
) -> Dict[str, Any]:
    """Chat with the agent including thesis context."""
    try:
        client_id = context.get("client_id") if context else None
        logger.info(f"Processing chat request from client {client_id}")

        try:
            conversation_uuid = UUID(conversation_id)
            thesis_uuid = UUID(thesis_id)
        except ValueError as e:
            logger.error(f"Invalid UUID format: {e}")
            raise Exception(f"Invalid ID format: {str(e)}")

        async with AsyncSession(async_engine) as db_session:
            chat_response: Response = await conversation_service.chat_with_agent(
                conversation_id=conversation_uuid,
                message=message,
                thesis_id=thesis_uuid,
                chatbot_agent=chatbot_agent,
                thesis_service=thesis_service,
                db_session=db_session,
            )

            return {
                "answer": chat_response.answer,
                "conversation": {
                    "id": str(chat_response.conversation.id),
                    "name": chat_response.conversation.name,
                    "thesis_id": str(chat_response.conversation.thesis_id),
                    "created_at": (
                        chat_response.conversation.created_at.isoformat()
                        if chat_response.conversation.created_at
                        else None
                    ),
                    "updated_at": (
                        chat_response.conversation.updated_at.isoformat()
                        if chat_response.conversation.updated_at
                        else None
                    ),
                },
                "timestamp": asyncio.get_event_loop().time(),
                "client_id": client_id,
            }

    except Exception as e:
        logger.error(f"Error in chat method: {e}")
        raise

from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.base import Conversation as PydanticConversation
from repositories.conversation_repository import ConversationRepository
from services.base_service import BaseService


class ConversationService(BaseService):
    """Service layer for managing conversation metadata."""

    # Note: No direct RAGService dependency here based on refined plan

    async def create_conversation(
        self, db_session: AsyncSession, name: Optional[str] = None
    ) -> PydanticConversation:
        """Creates a new conversation."""
        repo = ConversationRepository(db_session)
        db_convo = await repo.create(name=name)
        return PydanticConversation.from_orm(db_convo)

    async def get_all_conversations(
        self, db_session: AsyncSession
    ) -> List[PydanticConversation]:
        """Retrieves all conversations."""
        repo = ConversationRepository(db_session)
        db_convos = await repo.get_all()
        return [PydanticConversation.from_orm(convo) for convo in db_convos]

    async def get_conversation_by_id(
        self, conversation_id: UUID, db_session: AsyncSession
    ) -> Optional[PydanticConversation]:
        """Retrieves a single conversation by ID."""
        repo = ConversationRepository(db_session)
        db_convo = await repo.get_by_id(conversation_id)
        return PydanticConversation.from_orm(db_convo) if db_convo else None

    async def update_conversation_name(
        self, conversation_id: UUID, name: str, db_session: AsyncSession
    ) -> Optional[PydanticConversation]:
        """Updates a conversation's name."""
        repo = ConversationRepository(db_session)
        updated_db_convo = await repo.update_name(conversation_id, name)
        return (
            PydanticConversation.from_orm(updated_db_convo)
            if updated_db_convo
            else None
        )

    async def delete_conversation(
        self, conversation_id: UUID, db_session: AsyncSession
    ) -> bool:
        """Deletes a conversation."""
        repo = ConversationRepository(db_session)
        deleted = await repo.delete(conversation_id)
        # Note: Deleting checkpoint history is handled separately in RAGService/router
        return deleted

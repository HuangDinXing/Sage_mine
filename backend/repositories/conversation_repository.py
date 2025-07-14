from typing import List, Optional
from uuid import UUID

from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from models.db import Conversation as DBConversation


class ConversationRepository:
    """Handles database operations for the Conversation model."""

    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(
        self, thesis_id: UUID, name: Optional[str] = None
    ) -> DBConversation:
        """Creates a new conversation record."""
        if thesis_id is None:
            raise ValueError("thesis_id is required when creating a conversation")

        new_convo = DBConversation(name=name or "New Conversation", thesis_id=thesis_id)
        self.db_session.add(new_convo)
        await self.db_session.commit()
        await self.db_session.refresh(new_convo)
        return new_convo

    async def get_all(self) -> List[DBConversation]:
        """Retrieves all conversations."""
        result = await self.db_session.execute(
            select(DBConversation).order_by(DBConversation.created_at.desc())
        )
        return result.scalars().all()

    async def get_by_id(self, conversation_id: UUID) -> Optional[DBConversation]:
        """Retrieves a single conversation by its ID."""
        result = await self.db_session.execute(
            select(DBConversation).filter(DBConversation.id == conversation_id)
        )
        return result.scalars().first()

    async def get_by_thesis_id(self, thesis_id: UUID) -> List[DBConversation]:
        """Retrieves all conversations for a specific thesis."""
        result = await self.db_session.execute(
            select(DBConversation)
            .filter(DBConversation.thesis_id == thesis_id)
            .order_by(DBConversation.created_at.desc())
        )
        return result.scalars().all()

    async def update_name(
        self, conversation_id: UUID, name: str
    ) -> Optional[DBConversation]:
        """Updates the name of a specific conversation."""
        stmt = (
            sqlalchemy_update(DBConversation)
            .where(DBConversation.id == conversation_id)
            .values(name=name)
            .returning(DBConversation)
        )
        result = await self.db_session.execute(stmt)
        updated_conversation = result.scalars().first()
        if updated_conversation:
            await self.db_session.commit()
            return updated_conversation
        else:
            await self.db_session.rollback()
            return None

    async def update(
        self, conversation_id: UUID, update_data: dict
    ) -> Optional[DBConversation]:
        """Updates a conversation with the provided data."""
        stmt = (
            sqlalchemy_update(DBConversation)
            .where(DBConversation.id == conversation_id)
            .values(**update_data)
            .returning(DBConversation)
        )
        result = await self.db_session.execute(stmt)
        updated_conversation = result.scalars().first()
        if updated_conversation:
            await self.db_session.commit()
            return updated_conversation
        else:
            await self.db_session.rollback()
            return None

    async def delete(self, conversation_id: UUID) -> bool:
        """Deletes a conversation."""
        stmt = sqlalchemy_delete(DBConversation).where(
            DBConversation.id == conversation_id
        )
        result = await self.db_session.execute(stmt)
        await self.db_session.commit()
        return result.rowcount > 0

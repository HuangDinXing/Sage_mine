from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

if TYPE_CHECKING:
    from sqlalchemy.engine import CursorResult

from models.db import Conversation as DBConversation


class ConversationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        thesis_id: UUID,
        name: str = "New Conversation",
    ) -> DBConversation:
        new_convo = DBConversation(name=name, thesis_id=thesis_id)
        self.session.add(new_convo)
        await self.session.flush()
        await self.session.refresh(new_convo)
        return new_convo

    async def get_by_id(self, conversation_id: UUID) -> DBConversation | None:
        result = await self.session.execute(
            select(DBConversation).filter(DBConversation.id == conversation_id),
        )
        return result.scalars().first()

    async def get_by_thesis_id(self, thesis_id: UUID) -> list[DBConversation]:
        result = await self.session.execute(
            select(DBConversation)
            .filter(DBConversation.thesis_id == thesis_id)
            .order_by(DBConversation.created_at.desc()),
        )
        return list(result.scalars().all())

    async def delete(self, conversation_id: UUID) -> bool:
        stmt = sqlalchemy_delete(DBConversation).where(
            DBConversation.id == conversation_id,
        )
        result: CursorResult[tuple[()]] = await self.session.execute(stmt)  # type: ignore[assignment]
        return bool(result.rowcount and result.rowcount > 0)

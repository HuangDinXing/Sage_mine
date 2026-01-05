from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import select
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession

from models.conversation import ConversationCreateData, ConversationUpdateData
from models.db import Conversation as DBConversation

if TYPE_CHECKING:
    from sqlalchemy.engine import CursorResult


class ConversationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ConversationCreateData) -> DBConversation:
        new_convo = DBConversation(
            name=data.name if data.name is not None else "New Conversation",
            thesis_id=data.thesis_id,
        )
        self.session.add(new_convo)
        await self.session.flush()
        await self.session.refresh(new_convo)
        return new_convo

    async def get_by_id(self, conversation_id: UUID) -> DBConversation | None:
        result = await self.session.execute(
            select(DBConversation).where(DBConversation.id == conversation_id),
        )
        return result.scalar_one_or_none()

    async def get_by_thesis_id(self, thesis_id: UUID) -> list[DBConversation]:
        result = await self.session.execute(
            select(DBConversation)
            .where(DBConversation.thesis_id == thesis_id)
            .order_by(DBConversation.created_at.desc()),
        )
        return list(result.scalars())

    async def update(self, data: ConversationUpdateData) -> DBConversation | None:
        update_values = data.model_dump(exclude={"conversation_id"})

        stmt = (
            sqlalchemy_update(DBConversation)
            .where(DBConversation.id == data.conversation_id)
            .values(**update_values)
            .returning(DBConversation)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()

        return result.scalar_one_or_none()

    async def delete(self, conversation_id: UUID) -> bool:
        stmt = sqlalchemy_delete(DBConversation).where(
            DBConversation.id == conversation_id,
        )
        result: CursorResult[tuple[()]] = await self.session.execute(stmt)  # type: ignore[assignment]
        return bool(result.rowcount and result.rowcount > 0)

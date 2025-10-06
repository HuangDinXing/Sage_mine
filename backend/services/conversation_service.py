from typing import Any
from uuid import UUID

from fastapi import HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from agents.agent import Agent
from agents.common.agent_utils import is_tool_call_message
from agents.common.checkpoint_manager import CheckpointManager
from models.base import Conversation, Message
from models.thesis.thesis import Thesis
from repositories.conversation_repository import ConversationRepository
from repositories.thesis_repository import ThesisRepository


class ConversationService:
    def __init__(
        self,
        checkpoint_manager: CheckpointManager,
        agent: Agent,
    ) -> None:
        self.__checkpoint_manager = checkpoint_manager
        self.__agent = agent

    async def create_conversation(
        self,
        thesis_id: UUID,
        session: AsyncSession,
        name: str | None = None,
    ) -> Conversation:
        conversation_repository = ConversationRepository(session=session)
        conversation = await conversation_repository.create(
            name=name,
            thesis_id=thesis_id,
        )
        return Conversation.model_validate(conversation)

    async def get_conversations_by_thesis_id(
        self,
        thesis_id: UUID,
        session: AsyncSession,
    ) -> list[Conversation]:
        conversation_repository = ConversationRepository(session=session)
        conversations = await conversation_repository.get_by_thesis_id(thesis_id)

        return [
            Conversation.model_validate(conversation) for conversation in conversations
        ]

    async def __get_conversation_by_id(
        self,
        conversation_id: UUID,
        session: AsyncSession,
    ) -> Conversation | None:
        conversation_repository = ConversationRepository(session=session)
        conversation = await conversation_repository.get_by_id(conversation_id)

        return Conversation.model_validate(conversation) if conversation else None

    async def chat(
        self,
        conversation_id: UUID,
        client_id: str,
        message: str,
        thesis_id: UUID,
        session: AsyncSession,
    ) -> None:
        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.get_by_id(thesis_id)

        if not db_thesis:
            raise HTTPException(status_code=404, detail="論文不存在")

        thesis = Thesis.model_validate(db_thesis)

        conversation = await self.__get_conversation_by_id(conversation_id, session)
        if not conversation:
            conversation = await self.create_conversation(
                thesis_id=thesis_id,
                session=session,
                name=thesis.title,
            )

        await self.__agent.chat(
            message=message,
            conversation_id=conversation_id,
            client_id=client_id,
            thesis=thesis,
        )

    async def get_conversation_history(
        self,
        conversation_id: UUID,
        session: AsyncSession,
    ) -> list[Message]:
        conversation = await self.__get_conversation_by_id(conversation_id, session)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        history_messages = await self.__checkpoint_manager.get_messages(
            conversation_id,
        )

        if not history_messages:
            return []

        filtered_messages = [
            msg
            for msg in history_messages
            if isinstance(msg, HumanMessage | AIMessage)
            and not is_tool_call_message(msg)
        ]

        return [
            Message(
                type=msg.type,
                content=self.__format_message_content(msg.content),
            )
            for msg in filtered_messages
        ]

    async def delete_conversation(
        self,
        conversation_id: UUID,
        session: AsyncSession,
    ) -> bool:
        conversation = await self.__get_conversation_by_id(conversation_id, session)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        await self.__checkpoint_manager.delete_checkpoint(conversation_id)

        conversation_repository = ConversationRepository(session=session)
        return await conversation_repository.delete(conversation_id)

    def __format_message_content(
        self,
        content: str | list[str | dict[str, Any]],
    ) -> str:
        if isinstance(content, list):
            return "\n".join(str(item) for item in content)

        return content

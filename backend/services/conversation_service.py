import asyncio
from uuid import UUID

from fastapi import HTTPException
from langchain_core.messages import SystemMessage
from langchain_core.output_parsers import StrOutputParser
from sqlalchemy.ext.asyncio import AsyncSession

from agents.agent import Agent
from agents.common.agent_utils import is_tool_call_message
from agents.common.checkpoint_manager import CheckpointManager
from models.base import Conversation, Message
from models.thesis.thesis import Thesis
from repositories.conversation_repository import ConversationRepository
from repositories.thesis_repository import ThesisRepository
from services.api_key_service import APIKeyService
from utils import logger


class ConversationService:
    def __init__(
        self,
        checkpoint_manager: CheckpointManager,
        agent: Agent,
        api_key_service: APIKeyService,
    ) -> None:
        self.__checkpoint_manager = checkpoint_manager
        self.__agent = agent
        self.__api_key_service = api_key_service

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
        client_id: UUID,
        message: str,
        thesis_id: UUID,
        user_id: UUID,
        session: AsyncSession,
    ) -> None:
        logger.info(
            "Starting conversation chat - client_id=%s conversation_id=%s user_id=%s thesis_id=%s",
            client_id,
            conversation_id,
            user_id,
            thesis_id,
        )

        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.get_by_id(thesis_id)

        if not db_thesis:
            logger.warning(
                "Thesis not found - thesis_id=%s client_id=%s", thesis_id, client_id
            )
            raise HTTPException(status_code=404, detail="論文不存在")

        thesis = Thesis.model_validate(db_thesis)

        conversation = await self.__get_conversation_by_id(conversation_id, session)
        if not conversation:
            logger.debug(
                "Creating new conversation for thesis_id=%s name=%s",
                thesis_id,
                thesis.title,
            )
            conversation = await self.create_conversation(
                thesis_id=thesis_id,
                session=session,
                name=thesis.title,
            )

        # Get user's API key
        try:
            api_key = await self.__api_key_service.get_api_key_for_user(
                session=session,
                user_id=user_id,
            )
        except Exception:
            logger.exception(
                "Failed to retrieve API key for user_id=%s client_id=%s",
                user_id,
                client_id,
            )
            raise

        # Execute chat with singleton agent using runtime API key
        try:
            logger.debug(
                "Calling agent.chat - client_id=%s conversation_id=%s",
                client_id,
                conversation_id,
            )
            await self.__agent.chat(
                message=message,
                conversation_id=conversation_id,
                client_id=client_id,
                user_id=user_id,
                thesis=thesis,
                api_key=api_key,
            )
            logger.info(
                "Agent chat finished - client_id=%s conversation_id=%s",
                client_id,
                conversation_id,
            )
        except Exception:
            logger.exception(
                "Agent.chat failed for client_id=%s conversation_id=%s",
                client_id,
                conversation_id,
            )
            raise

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
            if not is_tool_call_message(msg) and not isinstance(msg, SystemMessage)
        ]

        if not filtered_messages:
            return []

        parser = StrOutputParser()

        contents = await asyncio.gather(
            *(parser.ainvoke(msg) for msg in filtered_messages),
        )

        return [
            Message(type=msg.type, content=content)
            for msg, content in zip(filtered_messages, contents, strict=False)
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

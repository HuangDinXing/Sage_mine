import asyncio
from uuid import UUID

from fastapi import HTTPException
from langchain_core.messages import SystemMessage
from langchain_core.output_parsers import StrOutputParser
from sqlalchemy.ext.asyncio import AsyncSession

from agents.agent import Agent
from agents.common.agent_utils import is_tool_call_message
from agents.common.checkpoint_manager import CheckpointManager
from models import Message
from models.agent import ChatRequestData
from models.conversation import ConversationCreateData, ConversationResponse
from models.thesis.thesis import ThesisResponse
from repositories.conversation_repository import ConversationRepository
from repositories.thesis_repository import ThesisRepository
from utils.logging_config import get_logger

logger = get_logger(__name__)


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
    ) -> ConversationResponse:
        repo_data = ConversationCreateData(
            thesis_id=thesis_id,
            name=name,
        )

        conversation_repository = ConversationRepository(session=session)
        conversation = await conversation_repository.create(repo_data)
        return ConversationResponse.model_validate(conversation)

    async def get_conversations_by_thesis_id(
        self,
        thesis_id: UUID,
        session: AsyncSession,
    ) -> list[ConversationResponse]:
        conversation_repository = ConversationRepository(session=session)
        conversations = await conversation_repository.get_by_thesis_id(thesis_id)

        return [
            ConversationResponse.model_validate(conversation)
            for conversation in conversations
        ]

    async def __get_conversation_by_id(
        self,
        conversation_id: UUID,
        session: AsyncSession,
    ) -> ConversationResponse | None:
        conversation_repository = ConversationRepository(session=session)
        conversation = await conversation_repository.get_by_id(conversation_id)

        return (
            ConversationResponse.model_validate(conversation) if conversation else None
        )

    async def chat(
        self,
        request: ChatRequestData,
        session: AsyncSession,
    ) -> None:
        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.get_by_id(request.thesis_id)

        if not db_thesis:
            logger.warning(
                "thesis_not_found",
                thesis_id=str(request.thesis_id),
                client_id=request.client_id,
                user_id=str(request.user_id),
            )
            raise HTTPException(status_code=404, detail="論文不存在")

        thesis = ThesisResponse.model_validate(db_thesis)

        conversation = await self.__get_conversation_by_id(
            request.conversation_id, session,
        )
        if not conversation:
            conversation = await self.create_conversation(
                thesis_id=request.thesis_id,
                session=session,
                name=thesis.title,
            )

        try:
            await self.__agent.chat(
                message=request.message,
                conversation_id=request.conversation_id,
                client_id=request.client_id,
                user_id=request.user_id,
                thesis=thesis,
            )
        except Exception as e:
            logger.exception(
                "agent_chat_failed",
                client_id=request.client_id,
                conversation_id=str(request.conversation_id),
                user_id=str(request.user_id),
                thesis_id=str(request.thesis_id),
                error=str(e),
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

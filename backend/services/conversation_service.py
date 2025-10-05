from uuid import UUID

from fastapi import HTTPException
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from agents.agent import Agent
from agents.common.checkpoint_manager import CheckpointManager
from models.base import Conversation as PydanticConversation
from models.base import Message as PydanticMessage
from repositories.conversation_repository import ConversationRepository
from services.base_service import BaseService
from services.thesis_service import ThesisService
from utils import logger


class ConversationService(BaseService):
    """Service layer for managing conversation metadata and chat operations."""

    def __init__(self, checkpoint_manager: CheckpointManager) -> None:
        """Initialize ConversationService with CheckpointManager.

        Args:
            checkpoint_manager (CheckpointManager): Shared checkpoint manager for conversation history.
        """
        super().__init__()
        self.__checkpoint_manager = checkpoint_manager

    async def create_conversation(
        self,
        db_session: AsyncSession,
        thesis_id: UUID,
        name: str | None = None,
    ) -> PydanticConversation:
        """Creates a new conversation."""
        repo = ConversationRepository(db_session)
        db_convo = await repo.create(name=name, thesis_id=thesis_id)
        return PydanticConversation.from_orm(db_convo)

    async def get_all_conversations(
        self,
        db_session: AsyncSession,
    ) -> list[PydanticConversation]:
        """Retrieves all conversations."""
        repo = ConversationRepository(db_session)
        db_convos = await repo.get_all()
        return [PydanticConversation.from_orm(convo) for convo in db_convos]

    async def get_conversations_by_thesis_id(
        self,
        thesis_id: UUID,
        db_session: AsyncSession,
    ) -> list[PydanticConversation]:
        """Retrieves all conversations for a specific thesis."""
        repo = ConversationRepository(db_session)
        db_convos = await repo.get_by_thesis_id(thesis_id)
        return [PydanticConversation.from_orm(convo) for convo in db_convos]

    async def get_conversation_by_id(
        self,
        conversation_id: UUID,
        db_session: AsyncSession,
    ) -> PydanticConversation | None:
        """Retrieves a single conversation by ID."""
        repo = ConversationRepository(db_session)
        db_convo = await repo.get_by_id(conversation_id)
        return PydanticConversation.from_orm(db_convo) if db_convo else None

    async def update_conversation_name(
        self,
        conversation_id: UUID,
        name: str,
        db_session: AsyncSession,
    ) -> PydanticConversation | None:
        """Updates a conversation's name."""
        repo = ConversationRepository(db_session)
        updated_db_convo = await repo.update_name(conversation_id, name)
        return (
            PydanticConversation.from_orm(updated_db_convo)
            if updated_db_convo
            else None
        )

    async def update_conversation(
        self,
        conversation_id: UUID,
        update_data: dict,
        db_session: AsyncSession,
    ) -> PydanticConversation | None:
        """Updates a conversation with the provided data."""
        repo = ConversationRepository(db_session)
        updated_db_convo = await repo.update(conversation_id, update_data)
        return (
            PydanticConversation.from_orm(updated_db_convo)
            if updated_db_convo
            else None
        )

    async def delete_conversation(
        self,
        conversation_id: UUID,
        db_session: AsyncSession,
    ) -> bool:
        """Deletes a conversation."""
        repo = ConversationRepository(db_session)
        return await repo.delete(conversation_id)
        # Note: Deleting checkpoint history is handled separately in RAGService/router

    async def chat(
        self,
        conversation_id: UUID,
        client_id: str,
        message: str,
        thesis_id: UUID,
        agent: Agent,
        thesis_service: ThesisService,
        db_session: AsyncSession,
    ) -> None:
        thesis = await thesis_service.get_thesis_by_id(
            thesis_id,
            db_session,
        )

        if not thesis:
            raise HTTPException(status_code=404, detail="論文不存在")

        try:
            conversation = await self.get_conversation_by_id(
                conversation_id,
                db_session,
            )
            if not conversation:
                raise HTTPException(status_code=404, detail="Conversation not found")
        except HTTPException:
            raise
        except Exception:
            conversation: PydanticConversation = await self.create_conversation(
                db_session=db_session,
                thesis_id=thesis_id,
                name=thesis.title,
            )

        await agent.chat(
            message=message,
            conversation_id=conversation_id,
            client_id=client_id,
            thesis=thesis,
        )

    async def get_conversation_history(
        self,
        conversation_id: UUID,
        db_session: AsyncSession,
    ) -> list[PydanticMessage]:
        """獲取對話歷史"""
        # 驗證對話存在性
        conversation = await self.get_conversation_by_id(conversation_id, db_session)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        logger.info(
            "Retrieving conversation history for conversation: %s",
            str(conversation_id),
        )

        messages: list[PydanticMessage] = []

        try:
            # 從 CheckpointManager 獲取 messages
            history_messages = await self.__checkpoint_manager.get_messages(
                conversation_id,
            )

            if history_messages:
                # Filter messages to include only human and AI exchanges
                filtered_messages = [
                    msg
                    for msg in history_messages
                    if isinstance(msg, HumanMessage | AIMessage)
                    and not self.__is_tool_call(msg)
                ]

                # Convert to Pydantic messages
                messages = [
                    PydanticMessage(
                        type=msg.type,
                        content=self.__format_message_content(msg.content),
                    )
                    for msg in filtered_messages
                ]

                logger.info(
                    "Retrieved %d messages for conversation: %s",
                    len(messages),
                    str(conversation_id),
                )
            else:
                logger.info(
                    "No checkpoint found for conversation: %s",
                    str(conversation_id),
                )

        except Exception as e:
            logger.error(
                "Failed to retrieve conversation history for %s: %s",
                str(conversation_id),
                str(e),
                exc_info=True,
            )
            # Return empty list instead of raising to maintain API stability

        return messages

    async def clear_conversation_history(
        self,
        conversation_id: UUID,
        db_session: AsyncSession,
    ) -> bool:
        """清除對話歷史並刪除對話記錄"""
        # 驗證對話存在性
        conversation = await self.get_conversation_by_id(conversation_id, db_session)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        logger.info(
            "Clearing conversation history for conversation: %s",
            str(conversation_id),
        )

        try:
            # 使用 CheckpointManager 刪除 checkpoint thread
            await self.__checkpoint_manager.delete_checkpoint(conversation_id)

            logger.info(
                "Successfully cleared conversation history for: %s",
                str(conversation_id),
            )

            # 刪除資料庫中的對話記錄
            return await self.delete_conversation(conversation_id, db_session)

        except Exception as e:
            logger.error(
                "Failed to clear conversation history for %s: %s",
                str(conversation_id),
                str(e),
                exc_info=True,
            )
            raise HTTPException(status_code=500, detail="清除對話歷史失敗") from e

    def __is_tool_call(self, message: AnyMessage) -> bool:
        """Check if a message is a tool call.

        Args:
            message (AnyMessage): The message to check.

        Returns:
            bool: True if the message is a tool call, False otherwise.
        """
        return isinstance(message, AIMessage) and bool(message.tool_calls)

    def __format_message_content(self, content: str | list[str | dict]) -> str:
        """Format message content for display.

        Args:
            content: The content to format (string, list, or dict).

        Returns:
            str: Formatted message content.
        """
        if isinstance(content, list):
            return "\n".join([self.__format_message_content(item) for item in content])
        if isinstance(content, dict):
            return "\n".join([f"{key}: {value}" for key, value in content.items()])

        return str(content)

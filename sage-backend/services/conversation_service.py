from uuid import UUID

import structlog
from fastapi import HTTPException
from langchain_core.messages import AnyMessage, SystemMessage

from agents.chat.agent import Agent
from agents.common.agent_utils import is_tool_call_message
from agents.common.checkpoint_manager import CheckpointManager
from core.uow import UnitOfWork
from schemas import Message
from schemas.agent import ChatRequestData
from schemas.conversation import ConversationCreateData, ConversationResponse
from schemas.thesis.thesis import ThesisResponse

logger = structlog.get_logger()


def _message_text(message: AnyMessage) -> str:
    """Extract plain text from a stored message without invoking a Runnable.

    Using StrOutputParser().ainvoke() here would emit a LangSmith run per
    message, flooding the trace project with the conversation history every
    time it is loaded. Content is either a string or a list of content blocks.
    """
    content = message.content
    if isinstance(content, str):
        return content

    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
    return "".join(parts)


class ConversationService:
    def __init__(
        self,
        uow: UnitOfWork,
        checkpoint_manager: CheckpointManager,
        agent: Agent,
    ) -> None:
        self._uow = uow
        self.__checkpoint_manager = checkpoint_manager
        self.__agent = agent

    async def create_conversation(
        self,
        thesis_id: UUID,
        name: str | None = None,
    ) -> ConversationResponse:
        repo_data = ConversationCreateData(
            thesis_id=thesis_id,
            name=name,
        )

        conversation = await self._uow.conversations.create(repo_data)
        return ConversationResponse.model_validate(conversation)

    async def get_conversations_by_thesis_id(
        self,
        thesis_id: UUID,
    ) -> list[ConversationResponse]:
        conversations = await self._uow.conversations.get_by_thesis_id(thesis_id)

        return [
            ConversationResponse.model_validate(conversation)
            for conversation in conversations
        ]

    async def __get_conversation_by_id(
        self,
        conversation_id: UUID,
    ) -> ConversationResponse | None:
        conversation = await self._uow.conversations.get_by_id(conversation_id)

        return (
            ConversationResponse.model_validate(conversation) if conversation else None
        )

    async def chat(
        self,
        request: ChatRequestData,
    ) -> None:
        db_thesis = await self._uow.theses.get_by_id(request.thesis_id)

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
            request.conversation_id,
        )
        if not conversation:
            conversation = await self.create_conversation(
                thesis_id=request.thesis_id,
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
    ) -> list[Message]:
        conversation = await self.__get_conversation_by_id(conversation_id)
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

        return [
            Message(type=msg.type, content=_message_text(msg))
            for msg in filtered_messages
        ]

    async def delete_conversation(
        self,
        conversation_id: UUID,
    ) -> bool:
        conversation = await self.__get_conversation_by_id(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        await self.__checkpoint_manager.delete_checkpoint(conversation_id)

        return await self._uow.conversations.delete(conversation_id)

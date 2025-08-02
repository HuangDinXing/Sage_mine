from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from agents.agent import Chatbot
from models.base import Conversation as PydanticConversation
from models.base import Message as PydanticMessage
from models.base import Response
from models.thesis import Thesis as PydanticThesis
from repositories.conversation_repository import ConversationRepository
from services.base_service import BaseService
from services.thesis_service import ThesisService


class ConversationService(BaseService):
    """Service layer for managing conversation metadata and chat operations."""

    # Note: No direct RAGService dependency here based on refined plan

    async def create_conversation(
        self, db_session: AsyncSession, thesis_id: UUID, name: Optional[str] = None
    ) -> PydanticConversation:
        """Creates a new conversation."""
        repo = ConversationRepository(db_session)
        db_convo = await repo.create(name=name, thesis_id=thesis_id)
        return PydanticConversation.from_orm(db_convo)

    async def get_all_conversations(
        self, db_session: AsyncSession
    ) -> List[PydanticConversation]:
        """Retrieves all conversations."""
        repo = ConversationRepository(db_session)
        db_convos = await repo.get_all()
        return [PydanticConversation.from_orm(convo) for convo in db_convos]

    async def get_conversations_by_thesis_id(
        self, thesis_id: UUID, db_session: AsyncSession
    ) -> List[PydanticConversation]:
        """Retrieves all conversations for a specific thesis."""
        repo = ConversationRepository(db_session)
        db_convos = await repo.get_by_thesis_id(thesis_id)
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

    async def update_conversation(
        self, conversation_id: UUID, update_data: dict, db_session: AsyncSession
    ) -> Optional[PydanticConversation]:
        """Updates a conversation with the provided data."""
        repo = ConversationRepository(db_session)
        updated_db_convo = await repo.update(conversation_id, update_data)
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

    async def chat_with_agent(
        self,
        conversation_id: UUID,
        message: str,
        thesis_id: UUID,
        chatbot_agent: Chatbot,
        thesis_service: ThesisService,
        db_session: AsyncSession,
    ) -> Response:
        """處理與聊天機器人的對話邏輯"""
        # 獲取論文資料
        thesis: PydanticThesis = await thesis_service.get_thesis_by_id(
            thesis_id, db_session
        )

        if not thesis:
            raise HTTPException(status_code=404, detail="論文不存在")

        # 檢查對話是否存在，不存在則創建
        try:
            conversation: PydanticConversation = await self.get_conversation_by_id(
                conversation_id, db_session
            )
            if not conversation:
                raise HTTPException(status_code=404, detail="Conversation not found")
        except HTTPException:
            # 如果是 HTTPException 就直接重新拋出
            raise
        except:
            # 其他異常則創建新對話
            conversation: PydanticConversation = await self.create_conversation(
                db_session=db_session, thesis_id=thesis_id, name=thesis.title
            )

        # 與聊天機器人對話
        response = await chatbot_agent.chat(
            message=message,
            conversation_id=conversation_id,
            thesis=thesis,
        )

        return Response(answer=response, conversation=conversation)

    async def get_conversation_history(
        self,
        conversation_id: UUID,
        chatbot_agent: Chatbot,
        db_session: AsyncSession,
    ) -> List[PydanticMessage]:
        """獲取對話歷史"""
        # 驗證對話存在性
        conversation = await self.get_conversation_by_id(conversation_id, db_session)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        # 從聊天機器人獲取歷史記錄
        history = await chatbot_agent.get_conversation_history(conversation_id)
        return history

    async def clear_conversation_history(
        self,
        conversation_id: UUID,
        chatbot_agent: Chatbot,
        db_session: AsyncSession,
    ) -> bool:
        """清除對話歷史並刪除對話記錄"""
        # 驗證對話存在性
        conversation = await self.get_conversation_by_id(conversation_id, db_session)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        # 清除聊天機器人的對話歷史
        success = await chatbot_agent.clear_conversation_history(conversation_id)
        if not success:
            raise HTTPException(status_code=500, detail="清除對話歷史失敗")

        # 刪除資料庫中的對話記錄
        deleted = await self.delete_conversation(conversation_id, db_session)
        return deleted

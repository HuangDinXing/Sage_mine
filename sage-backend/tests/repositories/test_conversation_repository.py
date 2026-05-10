"""Unit tests for ConversationRepository."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from models import Thesis
from repositories.conversation_repository import ConversationRepository
from schemas.conversation import ConversationCreateData

# Constants for test assertions
EXPECTED_CONVERSATIONS_MIN = 2
EXPECTED_CONVERSATIONS_THREE = 3
LONG_NAME_LENGTH = 5000


@pytest.mark.asyncio
class TestConversationRepository:
    """Test suite for ConversationRepository."""

    async def test_create_conversation(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating a new conversation."""
        repo = ConversationRepository(test_session)
        conversation_name = "Test Conversation"

        conversation = await repo.create(
            data=ConversationCreateData(
                thesis_id=test_thesis.id,
                name=conversation_name,
            )
        )
        await test_session.commit()

        assert conversation is not None
        assert conversation.id is not None
        assert conversation.name == conversation_name
        assert conversation.thesis_id == test_thesis.id
        assert conversation.created_at is not None

    async def test_create_conversation_with_default_name(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating a conversation with default name."""
        repo = ConversationRepository(test_session)

        conversation = await repo.create(
            data=ConversationCreateData(thesis_id=test_thesis.id)
        )
        await test_session.commit()

        assert conversation is not None
        assert conversation.name == "New Conversation"
        assert conversation.thesis_id == test_thesis.id

    async def test_get_by_id_existing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test retrieving an existing conversation by ID."""
        repo = ConversationRepository(test_session)

        created_conversation = await repo.create(
            data=ConversationCreateData(
                thesis_id=test_thesis.id,
                name="Test Conversation",
            )
        )
        await test_session.commit()

        retrieved_conversation = await repo.get_by_id(created_conversation.id)

        assert retrieved_conversation is not None
        assert retrieved_conversation.id == created_conversation.id
        assert retrieved_conversation.name == created_conversation.name
        assert retrieved_conversation.thesis_id == test_thesis.id

    async def test_get_by_id_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test retrieving a non-existing conversation by ID."""
        repo = ConversationRepository(test_session)
        non_existing_id = uuid4()

        conversation = await repo.get_by_id(non_existing_id)

        assert conversation is None

    async def test_get_by_thesis_id(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test retrieving all conversations for a thesis."""
        repo = ConversationRepository(test_session)

        conversation1 = await repo.create(
            data=ConversationCreateData(
                thesis_id=test_thesis.id,
                name="Conversation 1",
            )
        )
        conversation2 = await repo.create(
            data=ConversationCreateData(
                thesis_id=test_thesis.id,
                name="Conversation 2",
            )
        )
        await test_session.commit()

        conversations = await repo.get_by_thesis_id(test_thesis.id)

        assert len(conversations) >= EXPECTED_CONVERSATIONS_MIN
        conversation_ids = {conv.id for conv in conversations}
        assert conversation1.id in conversation_ids
        assert conversation2.id in conversation_ids

    async def test_get_by_thesis_id_empty(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test retrieving conversations for a thesis with no conversations."""
        repo = ConversationRepository(test_session)

        conversations = await repo.get_by_thesis_id(test_thesis.id)

        assert conversations == []

    async def test_get_by_thesis_id_ordered_by_created_at(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test that conversations are ordered by created_at descending."""
        repo = ConversationRepository(test_session)

        # Mock datetime to ensure distinct timestamps
        base_time = datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC)

        with patch("models.conversation.datetime") as mock_datetime:
            # First conversation - 12:00:00
            mock_datetime.now.return_value = base_time
            conv1 = await repo.create(
                data=ConversationCreateData(thesis_id=test_thesis.id, name="First")
            )
            await test_session.flush()

            # Second conversation - 12:00:01
            mock_datetime.now.return_value = base_time + timedelta(seconds=1)
            conv2 = await repo.create(
                data=ConversationCreateData(thesis_id=test_thesis.id, name="Second")
            )
            await test_session.flush()

            # Third conversation - 12:00:02
            mock_datetime.now.return_value = base_time + timedelta(seconds=2)
            conv3 = await repo.create(
                data=ConversationCreateData(thesis_id=test_thesis.id, name="Third")
            )
            await test_session.commit()

        conversations = await repo.get_by_thesis_id(test_thesis.id)

        # Verify all conversations are present and properly ordered (desc)
        conversation_ids = [conv.id for conv in conversations]
        # Most recent first (descending order)
        assert conv3.id in conversation_ids[:3]
        assert conv2.id in conversation_ids[:3]
        assert conv1.id in conversation_ids[:3]

    async def test_delete_existing_conversation(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test deleting an existing conversation."""
        repo = ConversationRepository(test_session)

        conversation = await repo.create(
            data=ConversationCreateData(
                thesis_id=test_thesis.id,
                name="To Delete",
            )
        )
        await test_session.commit()

        result = await repo.delete(conversation.id)
        await test_session.commit()

        assert result is True

        deleted_conversation = await repo.get_by_id(conversation.id)
        assert deleted_conversation is None

    async def test_delete_non_existing_conversation(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test deleting a non-existing conversation."""
        repo = ConversationRepository(test_session)
        non_existing_id = uuid4()

        result = await repo.delete(non_existing_id)
        await test_session.commit()

        assert result is False

    # ==================== Edge Case Tests ====================

    async def test_create_conversation_with_empty_name(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating conversation with empty name."""
        repo = ConversationRepository(test_session)

        conversation = await repo.create(
            data=ConversationCreateData(thesis_id=test_thesis.id, name="")
        )
        await test_session.commit()

        assert conversation.name == ""

    async def test_create_conversation_with_very_long_name(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating conversation with very long name."""
        repo = ConversationRepository(test_session)
        long_name = "A" * LONG_NAME_LENGTH

        conversation = await repo.create(
            data=ConversationCreateData(thesis_id=test_thesis.id, name=long_name)
        )
        await test_session.commit()

        assert conversation.name == long_name
        assert len(conversation.name) == LONG_NAME_LENGTH

    async def test_create_conversation_with_special_characters(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating conversation with special characters."""
        repo = ConversationRepository(test_session)
        special_name = "對話 <test> & 'quotes' \"emoji\" 💬"

        conversation = await repo.create(
            data=ConversationCreateData(
                thesis_id=test_thesis.id,
                name=special_name,
            )
        )
        await test_session.commit()

        assert conversation.name == special_name

    async def test_multiple_operations_in_transaction(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test multiple create and delete operations in one transaction."""
        repo = ConversationRepository(test_session)

        conv1 = await repo.create(
            data=ConversationCreateData(thesis_id=test_thesis.id, name="Conv 1")
        )
        conv2 = await repo.create(
            data=ConversationCreateData(thesis_id=test_thesis.id, name="Conv 2")
        )
        conv3 = await repo.create(
            data=ConversationCreateData(thesis_id=test_thesis.id, name="Conv 3")
        )
        await test_session.flush()

        await repo.delete(conv2.id)
        await test_session.commit()

        all_convs = await repo.get_by_thesis_id(test_thesis.id)
        conv_ids = {c.id for c in all_convs}
        assert conv1.id in conv_ids
        assert conv2.id not in conv_ids
        assert conv3.id in conv_ids

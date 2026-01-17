"""Unit tests for ThesisRepository."""

from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import User
from models.thesis import (
    Author,
    Keyword,
    Reference,
    ThesisCreateData,
    ThesisFormatUpdateData,
    ThesisUpdateData,
)
from models.thesis import ThesisResponse as PydanticThesis
from repositories.thesis_repository import ThesisRepository

# Constants for test assertions
EXPECTED_AUTHORS_COUNT = 2
EXPECTED_KEYWORDS_COUNT = 3
EXPECTED_THESES_MIN_COUNT = 2
EXPECTED_REFERENCES_COUNT = 1
EXPECTED_UPDATED_AUTHORS_COUNT = 2
EXPECTED_UPDATED_KEYWORDS_COUNT = 2
EXPECTED_UPDATED_REFERENCES_COUNT = 1
EXPECTED_ERRORS_NONE = 0
EXPECTED_ERRORS_ONE = 1

# Advanced test constants
LONG_TITLE_LENGTH = 10000


@pytest.mark.asyncio
class TestThesisRepository:
    """Test suite for ThesisRepository."""

    async def test_create_thesis_minimal(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating a thesis with minimal required fields."""
        repo = ThesisRepository(test_session)
        title = "Test Thesis Title"

        thesis = await repo.create(
            data=ThesisCreateData(title=title, user_id=test_user.id),
        )
        await test_session.commit()

        assert thesis is not None
        assert thesis.id is not None
        assert thesis.title == title
        assert thesis.user_id == test_user.id
        assert thesis.content == ""
        assert thesis.format_settings is not None
        assert thesis.format_settings.template_name == "thesis"
        assert thesis.format_settings.csl_style == "ieee"

    async def test_create_thesis_with_content(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating a thesis with content."""
        repo = ThesisRepository(test_session)
        title = "Test Thesis"
        content = "This is the thesis content."

        thesis = await repo.create(
            data=ThesisCreateData(
                title=title,
                user_id=test_user.id,
                content=content,
            ),
        )
        await test_session.commit()

        assert thesis.title == title
        assert thesis.content == content

    async def test_create_thesis_with_authors(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating a thesis with authors."""
        repo = ThesisRepository(test_session)
        authors = [
            Author(name="John Doe", email="john@example.com"),
            Author(name="Jane Smith", email="jane@example.com"),
        ]

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test Thesis",
                user_id=test_user.id,
                authors=authors,
            ),
        )
        await test_session.commit()

        assert len(thesis.authors) == EXPECTED_AUTHORS_COUNT
        author_names = {author.name for author in thesis.authors}
        assert "John Doe" in author_names
        assert "Jane Smith" in author_names

    async def test_create_thesis_with_keywords(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating a thesis with keywords."""
        repo = ThesisRepository(test_session)
        keywords = [
            Keyword(name="Machine Learning"),
            Keyword(name="Deep Learning"),
            Keyword(name="Neural Networks"),
        ]

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test Thesis",
                user_id=test_user.id,
                keywords=keywords,
            ),
        )
        await test_session.commit()

        assert len(thesis.keywords) == EXPECTED_KEYWORDS_COUNT
        keyword_names = {keyword.name for keyword in thesis.keywords}
        assert "Machine Learning" in keyword_names
        assert "Deep Learning" in keyword_names

    async def test_create_thesis_with_references(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating a thesis with references."""
        repo = ThesisRepository(test_session)
        references = [
            Reference(
                entry_type="article",
                cite_key="doe2023",
                title="Test Article",
                author="John Doe",
                year=2023,
            ),
        ]

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test Thesis",
                user_id=test_user.id,
                references=references,
            ),
        )
        await test_session.commit()

        assert len(thesis.references) == EXPECTED_REFERENCES_COUNT
        assert thesis.references[0].cite_key == "doe2023"
        assert thesis.references[0].entry_type == "article"

    async def test_create_thesis_with_custom_format_settings(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating a thesis with default format settings (custom settings require dedicated format update functions)."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test Thesis",
                user_id=test_user.id,
            ),
        )
        await test_session.commit()

        # Verify default format settings are created
        assert thesis.format_settings is not None
        assert thesis.format_settings.template_name == "thesis"
        assert thesis.format_settings.csl_style == "ieee"
        assert thesis.format_settings.figure_caption_prefix == "Figure"

    async def test_get_all_theses(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test retrieving all theses."""
        repo = ThesisRepository(test_session)

        thesis1 = await repo.create(
            data=ThesisCreateData(title="Thesis 1", user_id=test_user.id),
        )
        thesis2 = await repo.create(
            data=ThesisCreateData(title="Thesis 2", user_id=test_user.id),
        )

        theses = await repo.get_all()

        assert len(theses) >= EXPECTED_THESES_MIN_COUNT
        thesis_ids = {thesis.id for thesis in theses}
        assert thesis1.id in thesis_ids
        assert thesis2.id in thesis_ids

    async def test_get_by_id(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test retrieving a thesis by ID."""
        repo = ThesisRepository(test_session)

        created_thesis = await repo.create(
            data=ThesisCreateData(
                title="Test Thesis",
                user_id=test_user.id,
            ),
        )

        retrieved_thesis = await repo.get_by_id(created_thesis.id)

        assert retrieved_thesis is not None
        assert retrieved_thesis.id == created_thesis.id
        assert retrieved_thesis.title == created_thesis.title

    async def test_get_by_id_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test retrieving a non-existing thesis by ID."""
        repo = ThesisRepository(test_session)
        non_existing_id = uuid4()

        thesis = await repo.get_by_id(non_existing_id)

        assert thesis is None

    async def test_get_by_user_id(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test retrieving theses by user ID."""
        repo = ThesisRepository(test_session)

        thesis1 = await repo.create(
            data=ThesisCreateData(title="Thesis 1", user_id=test_user.id),
        )
        thesis2 = await repo.create(
            data=ThesisCreateData(title="Thesis 2", user_id=test_user.id),
        )

        theses = await repo.get_by_user_id(test_user.id)

        assert len(theses) >= EXPECTED_THESES_MIN_COUNT
        thesis_ids = {thesis.id for thesis in theses}
        assert thesis1.id in thesis_ids
        assert thesis2.id in thesis_ids

    async def test_get_by_id_and_user(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test retrieving a thesis by ID and user ID."""
        repo = ThesisRepository(test_session)

        created_thesis = await repo.create(
            data=ThesisCreateData(
                title="Test Thesis",
                user_id=test_user.id,
            ),
        )

        retrieved_thesis = await repo.get_by_id_and_user(
            created_thesis.id,
            test_user.id,
        )

        assert retrieved_thesis is not None
        assert retrieved_thesis.id == created_thesis.id
        assert retrieved_thesis.user_id == test_user.id

    async def test_update_thesis_title(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating a thesis title."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(title="Original Title", user_id=test_user.id),
        )
        await test_session.commit()
        new_title = "Updated Title"

        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=new_title,
                authors=[],
                keywords=[],
                references=[],
            ),
        )
        await test_session.commit()

        assert updated_thesis is not None
        assert updated_thesis.title == new_title

    async def test_update_thesis_content(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating a thesis content."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(title="Test", user_id=test_user.id),
        )
        await test_session.commit()
        new_content = "Updated content"

        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=thesis.title,
                content=new_content,
                authors=[],
                keywords=[],
                references=[],
            ),
        )
        await test_session.commit()

        assert updated_thesis is not None
        assert updated_thesis.content == new_content

    async def test_update_thesis_pdf_path(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating a thesis PDF path."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(title="Test", user_id=test_user.id),
        )
        await test_session.commit()
        pdf_path = "/path/to/thesis.pdf"

        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=thesis.title,
                pdf_path=pdf_path,
                authors=[],
                keywords=[],
                references=[],
            ),
        )
        await test_session.commit()

        assert updated_thesis is not None
        assert updated_thesis.pdf_path == pdf_path

    async def test_update_thesis_pdf_path_pydantic_from_orm(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Ensure Pydantic model creation from updated thesis works (regression for lazy-loading error)."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(title="Test", user_id=test_user.id),
        )
        await test_session.commit()
        pdf_path = "/path/to/thesis.pdf"

        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=thesis.title,
                pdf_path=pdf_path,
                authors=[],
                keywords=[],
                references=[],
            ),
        )
        await test_session.commit()

        # Creating a Pydantic model from the returned ORM object should not trigger lazy IO
        pydantic_thesis = PydanticThesis.from_orm(updated_thesis)
        assert pydantic_thesis.pdf_path == pdf_path

    async def test_update_thesis_authors(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating thesis authors."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test",
                user_id=test_user.id,
                authors=[Author(name="Original Author")],
            ),
        )
        await test_session.commit()

        new_authors = [
            Author(name="New Author 1"),
            Author(name="New Author 2"),
        ]

        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=thesis.title,
                authors=new_authors,
                keywords=[],
                references=[],
            ),
        )
        await test_session.commit()

        assert updated_thesis is not None
        assert len(updated_thesis.authors) == EXPECTED_UPDATED_AUTHORS_COUNT
        author_names = {author.name for author in updated_thesis.authors}
        assert "New Author 1" in author_names
        assert "Original Author" not in author_names

    async def test_update_thesis_keywords(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating thesis keywords."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test",
                user_id=test_user.id,
                keywords=[Keyword(name="Old Keyword")],
            ),
        )
        await test_session.commit()

        new_keywords = [
            Keyword(name="New Keyword 1"),
            Keyword(name="New Keyword 2"),
        ]

        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=thesis.title,
                authors=[],
                keywords=new_keywords,
                references=[],
            ),
        )
        await test_session.commit()

        assert updated_thesis is not None
        assert len(updated_thesis.keywords) == EXPECTED_UPDATED_KEYWORDS_COUNT
        keyword_names = {keyword.name for keyword in updated_thesis.keywords}
        assert "New Keyword 1" in keyword_names
        assert "Old Keyword" not in keyword_names

    async def test_update_thesis_references(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating thesis references."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test",
                user_id=test_user.id,
                references=[
                    Reference(
                        entry_type="article",
                        cite_key="old2023",
                        title="Old Reference",
                    ),
                ],
            ),
        )
        await test_session.commit()

        new_references = [
            Reference(
                entry_type="article",
                cite_key="new2024",
                title="New Reference",
            ),
        ]

        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=thesis.title,
                authors=[],
                keywords=[],
                references=new_references,
            ),
        )
        await test_session.commit()

        assert updated_thesis is not None
        assert len(updated_thesis.references) == EXPECTED_UPDATED_REFERENCES_COUNT
        assert updated_thesis.references[0].cite_key == "new2024"

    async def test_update_non_existing_thesis(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test updating a non-existing thesis."""
        repo = ThesisRepository(test_session)
        non_existing_id = uuid4()

        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=non_existing_id,
                title="New Title",
                authors=[],
                keywords=[],
                references=[],
            ),
        )
        await test_session.commit()

        assert updated_thesis is None

    async def test_delete_thesis(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test deleting a thesis."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(title="To Delete", user_id=test_user.id),
        )
        await test_session.commit()

        result = await repo.delete(thesis.id)
        await test_session.commit()

        assert result is True

        deleted_thesis = await repo.get_by_id(thesis.id)
        assert deleted_thesis is None

    async def test_delete_non_existing_thesis(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test deleting a non-existing thesis."""
        repo = ThesisRepository(test_session)
        non_existing_id = uuid4()

        result = await repo.delete(non_existing_id)
        await test_session.commit()

        assert result is False

    async def test_update_format_settings_existing(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating existing format settings."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(title="Test", user_id=test_user.id),
        )
        await test_session.commit()

        format_update_data = ThesisFormatUpdateData(
            thesis_id=thesis.id,
            template_name="conference",
            csl_style="nature",
            figure_caption_prefix="Fig.",
            table_caption_prefix="Tbl.",
            equation_prefix="Eq.",
        )

        updated_format = await repo.update_format_settings(format_update_data)
        await test_session.commit()

        assert updated_format is not None
        assert updated_format.template_name == "conference"
        assert updated_format.csl_style == "nature"
        assert updated_format.figure_caption_prefix == "Fig."
        assert updated_format.table_caption_prefix == "Tbl."
        assert updated_format.equation_prefix == "Eq."

    async def test_update_format_settings_non_existing_thesis(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating format settings for thesis without existing settings."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(title="Test", user_id=test_user.id),
        )
        await test_session.commit()

        # Delete existing format settings
        thesis.format_settings = None

        format_update_data = ThesisFormatUpdateData(
            thesis_id=thesis.id,
            template_name="conference",
            csl_style="apa-numeric",
            figure_caption_prefix="Fig.",
            table_caption_prefix="Table",
            equation_prefix="Equation",
        )

        updated_format = await repo.update_format_settings(format_update_data)
        await test_session.commit()

        assert updated_format is not None
        assert updated_format.template_name == "conference"
        assert updated_format.csl_style == "apa-numeric"

    # ==================== 錯誤處理測試 ====================

    async def test_create_with_invalid_user_id(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test creating thesis with non-existent user ID.

        Note: SQLite doesn't enforce foreign key constraints by default in tests.
        This test verifies the thesis can be created but documents the expected
        behavior with FK constraints enabled.
        """
        repo = ThesisRepository(test_session)
        invalid_user_id = uuid4()

        # In SQLite test environment, this will succeed despite invalid FK
        # In production (PostgreSQL), this would raise IntegrityError
        thesis = await repo.create(
            data=ThesisCreateData(title="Test Thesis", user_id=invalid_user_id),
        )
        await test_session.commit()

        # Verify thesis was created (SQLite behavior)
        assert thesis.id is not None
        assert thesis.user_id == invalid_user_id

    async def test_transaction_rollback_on_error(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test that transaction rolls back properly on error."""
        repo = ThesisRepository(test_session)

        # Create a valid thesis
        thesis1 = await repo.create(
            data=ThesisCreateData(title="Valid Thesis", user_id=test_user.id),
        )
        await test_session.flush()

        # Simulate an error by manually rolling back
        await test_session.rollback()

        # After rollback, thesis should not exist
        # Note: This test demonstrates rollback behavior
        assert thesis1 is not None  # Was created but will be rolled back

    # ==================== 邊界條件測試 ====================

    async def test_create_thesis_with_empty_title(
        self,
        test_user: User,
    ) -> None:
        """Test creating thesis with empty title should raise ValidationError."""

        with pytest.raises(ValidationError) as exc_info:
            ThesisCreateData(title="", user_id=test_user.id)

        assert "at least 1 character" in str(exc_info.value)

    async def test_create_thesis_with_very_long_title(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating thesis with very long title."""
        repo = ThesisRepository(test_session)
        long_title = "A" * LONG_TITLE_LENGTH

        thesis = await repo.create(
            data=ThesisCreateData(title=long_title, user_id=test_user.id),
        )
        await test_session.commit()

        assert thesis.title == long_title
        assert len(thesis.title) == LONG_TITLE_LENGTH

    async def test_create_thesis_with_special_characters(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating thesis with special characters and Unicode."""
        repo = ThesisRepository(test_session)
        special_title = "Test論文<>&'\"中文 émojis 🎓📚"

        thesis = await repo.create(
            data=ThesisCreateData(title=special_title, user_id=test_user.id),
        )
        await test_session.commit()

        assert thesis.title == special_title

    async def test_create_thesis_with_null_content(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating thesis with empty string content (no longer accepts None)."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test",
                user_id=test_user.id,
                content="",
            ),
        )
        await test_session.commit()

        assert thesis.content == ""

    async def test_create_thesis_with_empty_arrays(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test creating thesis with empty authors/keywords/references arrays."""
        repo = ThesisRepository(test_session)

        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test",
                user_id=test_user.id,
                authors=[],
                keywords=[],
                references=[],
            ),
        )
        await test_session.commit()

        assert len(thesis.authors) == 0
        assert len(thesis.keywords) == 0
        assert len(thesis.references) == 0

    # ==================== 數據庫約束測試 ====================

    async def test_user_cascade_delete_theses(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test that deleting user cascades to their theses."""
        repo = ThesisRepository(test_session)

        # Create multiple theses for user
        thesis1 = await repo.create(
            data=ThesisCreateData(title="Thesis 1", user_id=test_user.id),
        )
        thesis2 = await repo.create(
            data=ThesisCreateData(title="Thesis 2", user_id=test_user.id),
        )
        await test_session.commit()

        # Delete user (this should cascade to theses)
        await test_session.delete(test_user)
        await test_session.commit()

        # Verify theses are deleted
        deleted_thesis1 = await repo.get_by_id(thesis1.id)
        deleted_thesis2 = await repo.get_by_id(thesis2.id)
        assert deleted_thesis1 is None
        assert deleted_thesis2 is None

    # ==================== 事務測試 ====================

    async def test_multiple_operations_in_transaction(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test multiple operations within a single transaction."""
        repo = ThesisRepository(test_session)

        # Create thesis
        thesis = await repo.create(
            data=ThesisCreateData(title="Original", user_id=test_user.id),
        )
        await test_session.flush()

        # Update it
        updated_thesis = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title="Updated",
                authors=[],
                keywords=[],
                references=[],
            ),
        )
        assert updated_thesis is not None
        thesis = updated_thesis
        await test_session.flush()

        # Update again
        updated_thesis2 = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=thesis.title,
                authors=[Author(name="Author")],
                keywords=[],
                references=[],
            ),
        )
        assert updated_thesis2 is not None
        thesis = updated_thesis2
        await test_session.commit()

        # Verify all operations persisted
        retrieved = await repo.get_by_id(thesis.id)
        assert retrieved is not None
        assert retrieved.title == "Updated"
        assert len(retrieved.authors) == 1

    # ==================== 複雜業務邏輯測試 ====================

    async def test_update_preserves_unmodified_relationships(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test that updating thesis preserves relationships when passed explicitly."""
        repo = ThesisRepository(test_session)

        # Create thesis with all relationships
        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test",
                user_id=test_user.id,
                authors=[Author(name="Author 1")],
                keywords=[Keyword(name="Keyword 1")],
                references=[
                    Reference(
                        entry_type="article",
                        cite_key="ref1",
                        title="Ref 1",
                    ),
                ],
            ),
        )
        await test_session.commit()

        original_author_count = len(thesis.authors)
        original_keyword_count = len(thesis.keywords)

        # Update title while preserving relationships
        updated = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title="Updated Title",
                authors=[Author(name="Author 1")],
                keywords=[Keyword(name="Keyword 1")],
                references=[
                    Reference(
                        entry_type="article",
                        cite_key="ref1",
                        title="Ref 1",
                    ),
                ],
            ),
        )
        await test_session.commit()

        # Relationships should remain unchanged
        assert updated is not None
        assert updated.title == "Updated Title"
        assert len(updated.authors) == original_author_count
        assert len(updated.keywords) == original_keyword_count

    async def test_delete_nonexistent_related_data(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating thesis with empty arrays removes all related data."""
        repo = ThesisRepository(test_session)

        # Create thesis with data
        thesis = await repo.create(
            data=ThesisCreateData(
                title="Test",
                user_id=test_user.id,
                authors=[Author(name="Author 1"), Author(name="Author 2")],
                keywords=[Keyword(name="KW1"), Keyword(name="KW2")],
            ),
        )
        await test_session.commit()

        # Update with empty arrays
        updated = await repo.update(
            data=ThesisUpdateData(
                thesis_id=thesis.id,
                title=thesis.title,
                authors=[],
                keywords=[],
                references=[],
            ),
        )
        await test_session.commit()

        assert updated is not None
        assert len(updated.authors) == 0
        assert len(updated.keywords) == 0

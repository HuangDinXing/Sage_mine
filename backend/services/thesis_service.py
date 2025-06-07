from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.base import Thesis as PydanticThesis
from models.base import ThesisCreate, ThesisUpdate
from repositories.thesis_repository import ThesisRepository
from services.base_service import BaseService


class ThesisService(BaseService):
    """Service layer for managing thesis data."""

    async def create_thesis(
        self, db_session: AsyncSession, thesis_data: ThesisCreate, user_id: UUID
    ) -> PydanticThesis:
        """Creates a new thesis with validation."""
        repo = ThesisRepository(db_session)

        # Convert Pydantic models to dict
        authors_data = [author.dict() for author in thesis_data.authors]
        keywords_data = [keyword.dict() for keyword in thesis_data.keywords]
        references_data = [reference.dict() for reference in thesis_data.references]

        # Validate uniqueness constraints
        validation_errors = []

        author_errors = await repo.validate_authors_uniqueness(None, authors_data)
        validation_errors.extend(author_errors)

        reference_errors = await repo.validate_references_uniqueness(
            None, references_data
        )
        validation_errors.extend(reference_errors)

        if validation_errors:
            raise ValueError(f"Validation errors: {'; '.join(validation_errors)}")

        db_thesis = await repo.create(
            title=thesis_data.title,
            content=thesis_data.content,
            user_id=user_id,
            authors_data=authors_data,
            keywords_data=keywords_data,
            references_data=references_data,
        )
        return PydanticThesis.from_orm(db_thesis)

    async def get_all_theses(self, db_session: AsyncSession) -> List[PydanticThesis]:
        """Retrieves all theses."""
        repo = ThesisRepository(db_session)
        db_theses = await repo.get_all()
        return [PydanticThesis.from_orm(thesis) for thesis in db_theses]

    async def get_thesis_by_id(
        self, thesis_id: UUID, db_session: AsyncSession
    ) -> Optional[PydanticThesis]:
        """Retrieves a single thesis by ID."""
        repo = ThesisRepository(db_session)
        db_thesis = await repo.get_by_id(thesis_id)
        return PydanticThesis.from_orm(db_thesis) if db_thesis else None

    async def update_thesis(
        self, thesis_id: UUID, thesis_data: ThesisUpdate, db_session: AsyncSession
    ) -> Optional[PydanticThesis]:
        """Updates a thesis with validation."""
        repo = ThesisRepository(db_session)

        # Prepare update data
        update_kwargs = {}

        if thesis_data.title is not None:
            update_kwargs["title"] = thesis_data.title
        if thesis_data.content is not None:
            update_kwargs["content"] = thesis_data.content

        # Validate and prepare related entities if provided
        validation_errors = []

        if thesis_data.authors is not None:
            authors_data = [author.dict() for author in thesis_data.authors]
            author_errors = await repo.validate_authors_uniqueness(
                thesis_id, authors_data
            )
            validation_errors.extend(author_errors)
            update_kwargs["authors_data"] = authors_data

        if thesis_data.keywords is not None:
            keywords_data = [keyword.dict() for keyword in thesis_data.keywords]
            update_kwargs["keywords_data"] = keywords_data

        if thesis_data.references is not None:
            references_data = [reference.dict() for reference in thesis_data.references]
            reference_errors = await repo.validate_references_uniqueness(
                thesis_id, references_data
            )
            validation_errors.extend(reference_errors)
            update_kwargs["references_data"] = references_data

        if validation_errors:
            raise ValueError(f"Validation errors: {'; '.join(validation_errors)}")

        updated_db_thesis = await repo.update(thesis_id, **update_kwargs)
        return PydanticThesis.from_orm(updated_db_thesis) if updated_db_thesis else None

    async def delete_thesis(self, thesis_id: UUID, db_session: AsyncSession) -> bool:
        """Deletes a thesis."""
        repo = ThesisRepository(db_session)
        return await repo.delete(thesis_id)

    async def get_user_theses(
        self, db_session: AsyncSession, user_id: UUID
    ) -> List[PydanticThesis]:
        """Retrieves all theses for a specific user."""
        repo = ThesisRepository(db_session)
        db_theses = await repo.get_by_user_id(user_id)
        return [PydanticThesis.from_orm(thesis) for thesis in db_theses]

    async def get_user_thesis_by_id(
        self, thesis_id: UUID, user_id: UUID, db_session: AsyncSession
    ) -> Optional[PydanticThesis]:
        """Retrieves a single thesis by ID for a specific user."""
        repo = ThesisRepository(db_session)
        db_thesis = await repo.get_by_id_and_user(thesis_id, user_id)
        return PydanticThesis.from_orm(db_thesis) if db_thesis else None

    async def update_user_thesis(
        self,
        thesis_id: UUID,
        thesis_data: ThesisUpdate,
        user_id: UUID,
        db_session: AsyncSession,
    ) -> Optional[PydanticThesis]:
        """Updates a thesis for a specific user with validation."""
        repo = ThesisRepository(db_session)

        # First check if the thesis belongs to the user
        existing_thesis = await repo.get_by_id_and_user(thesis_id, user_id)
        if not existing_thesis:
            return None

        # Prepare update data
        update_kwargs = {}

        if thesis_data.title is not None:
            update_kwargs["title"] = thesis_data.title
        if thesis_data.content is not None:
            update_kwargs["content"] = thesis_data.content

        # Validate and prepare related entities if provided
        validation_errors = []

        if thesis_data.authors is not None:
            authors_data = [author.dict() for author in thesis_data.authors]
            author_errors = await repo.validate_authors_uniqueness(
                thesis_id, authors_data
            )
            validation_errors.extend(author_errors)
            update_kwargs["authors_data"] = authors_data

        if thesis_data.keywords is not None:
            keywords_data = [keyword.dict() for keyword in thesis_data.keywords]
            update_kwargs["keywords_data"] = keywords_data

        if thesis_data.references is not None:
            references_data = [reference.dict() for reference in thesis_data.references]
            reference_errors = await repo.validate_references_uniqueness(
                thesis_id, references_data
            )
            validation_errors.extend(reference_errors)
            update_kwargs["references_data"] = references_data

        if validation_errors:
            raise ValueError(f"Validation errors: {'; '.join(validation_errors)}")

        updated_db_thesis = await repo.update(thesis_id, **update_kwargs)
        return PydanticThesis.from_orm(updated_db_thesis) if updated_db_thesis else None

    async def delete_user_thesis(
        self, thesis_id: UUID, user_id: UUID, db_session: AsyncSession
    ) -> bool:
        """Deletes a thesis for a specific user."""
        repo = ThesisRepository(db_session)

        # First check if the thesis belongs to the user
        existing_thesis = await repo.get_by_id_and_user(thesis_id, user_id)
        if not existing_thesis:
            return False

        return await repo.delete(thesis_id)

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from config.config import Config
from models import (
    AuthorCreate,
    KeywordCreate,
    ReferenceCreate,
    ThesisCreateData,
    ThesisCreateRequest,
    ThesisUpdateData,
    ThesisUpdateRequest,
)
from models import Thesis as PydanticThesis
from models import ThesisFormat as PydanticThesisFormat
from repositories.image_repository import ImageRepository
from repositories.thesis_repository import ThesisRepository
from services.base_service import BaseService
from utils import FileUtil, ThesisVector, logger


class ThesisService(BaseService):
    def __init__(self, config: Config):
        super().__init__()
        self.config = config

    def _deduplicate_authors(self, authors: list[AuthorCreate]) -> None:
        """去除重複作者"""
        seen_names = set()
        unique_authors = []

        for author in authors:
            name_key = author.name.strip().lower()
            if name_key not in seen_names and name_key:
                seen_names.add(name_key)
                unique_authors.append(author)

        authors[:] = unique_authors

    def _deduplicate_keywords(self, keywords: list[KeywordCreate]) -> None:
        """去除重複關鍵字"""
        seen_names = set()
        unique_keywords = []

        for keyword in keywords:
            name_key = keyword.name.strip().lower()
            if name_key not in seen_names and name_key:
                seen_names.add(name_key)
                unique_keywords.append(keyword)

        keywords[:] = unique_keywords

    def _deduplicate_references(self, references: list[ReferenceCreate]) -> None:
        """去除重複參考文獻"""
        seen_keys = set()
        unique_references = []

        for reference in references:
            # 使用 cite_key 和 title 的組合作為唯一標識
            ref_key = f"{reference.cite_key}_{reference.title or ''}".strip().lower()
            if ref_key not in seen_keys and reference.cite_key:
                seen_keys.add(ref_key)
                unique_references.append(reference)

        references[:] = unique_references

    def _validate_authors_uniqueness(
        self,
        authors_data: list[dict[str, Any]],
    ) -> list[str]:
        """Validate authors uniqueness by checking duplicate names and emails."""
        errors = []
        seen_names = set()
        seen_emails = set()

        for author_data in authors_data:
            name = author_data["name"]
            email = author_data.get("email")

            if name in seen_names:
                errors.append(f"Author name '{name}' is duplicated")
            seen_names.add(name)

            if email and email in seen_emails:
                errors.append(f"Author email '{email}' is duplicated")
            if email:
                seen_emails.add(email)

        return errors

    def _validate_references_uniqueness(
        self,
        references_data: list[dict[str, Any]],
    ) -> list[str]:
        """Validate references uniqueness by checking duplicate cite_key."""
        errors = []
        seen_cite_keys = set()

        for reference_data in references_data:
            cite_key = reference_data["cite_key"]

            if cite_key in seen_cite_keys:
                errors.append(f"Reference cite_key '{cite_key}' is duplicated")
            seen_cite_keys.add(cite_key)

        return errors

    def _cleanup_thesis_data(self, thesis_data: ThesisCreateRequest) -> None:
        """Clean up thesis data by removing duplicates and validation."""
        if not thesis_data.title or not thesis_data.title.strip():
            thesis_data.title = "學術論文"

        self._deduplicate_authors(thesis_data.authors)  # type: ignore[arg-type]
        self._deduplicate_keywords(thesis_data.keywords)  # type: ignore[arg-type]
        self._deduplicate_references(thesis_data.references)  # type: ignore[arg-type]

    async def _delete_thesis_files(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        thesis: Any,
    ) -> None:
        """Delete all thesis-related files including images and PDF."""
        image_repository = ImageRepository(session=session)
        images = await image_repository.get_by_thesis_id(thesis_id)
        for image in images:
            try:
                FileUtil.delete_file(image.path)
            except Exception as e:
                logger.error("Failed to delete image file %s: %s", image.path, e)

        # Delete PDF file
        if thesis.pdf_path:
            try:
                FileUtil.delete_file(thesis.absolute_pdf_path)
            except Exception as e:
                logger.error("Failed to delete PDF file %s: %s", thesis.pdf_path, e)

    async def _validate_and_prepare_update_data(
        self,
        thesis_id: UUID,
        thesis_data: ThesisUpdateRequest,
    ) -> ThesisUpdateData:
        """Validate and prepare update data, converting Request to Repository format."""
        update_kwargs: dict[str, Any] = {
            "thesis_id": thesis_id,
            "title": thesis_data.title,
        }

        if thesis_data.content is not None:
            update_kwargs["content"] = thesis_data.content

        validation_errors = []

        if thesis_data.authors is not None:
            self._deduplicate_authors(thesis_data.authors)  # type: ignore[arg-type]
            authors_data = [author.dict() for author in thesis_data.authors]
            author_errors = self._validate_authors_uniqueness(authors_data)
            validation_errors.extend(author_errors)
            update_kwargs["authors_data"] = authors_data

        if thesis_data.keywords is not None:
            # 去重關鍵字
            self._deduplicate_keywords(thesis_data.keywords)  # type: ignore[arg-type]
            keywords_data = [keyword.dict() for keyword in thesis_data.keywords]
            update_kwargs["keywords_data"] = keywords_data

        if thesis_data.references is not None:
            self._deduplicate_references(thesis_data.references)  # type: ignore[arg-type]
            references_data = [reference.dict() for reference in thesis_data.references]
            reference_errors = self._validate_references_uniqueness(references_data)
            validation_errors.extend(reference_errors)
            update_kwargs["references_data"] = references_data

        if validation_errors:
            msg = f"Validation errors: {'; '.join(validation_errors)}"
            raise ValueError(msg)

        return ThesisUpdateData(**update_kwargs)

    async def create_thesis(
        self,
        session: AsyncSession,
        thesis_data: ThesisCreateRequest,
        user_id: UUID,
    ) -> PydanticThesis:
        """Creates a new thesis with validation."""
        # 清理和去重論文數據
        self._cleanup_thesis_data(thesis_data)

        # Convert Pydantic models to dict
        authors_data = [author.dict() for author in thesis_data.authors]
        keywords_data = [keyword.dict() for keyword in thesis_data.keywords]
        references_data = [reference.dict() for reference in thesis_data.references]

        # Validate uniqueness constraints
        validation_errors = []

        author_errors = self._validate_authors_uniqueness(authors_data)
        validation_errors.extend(author_errors)

        reference_errors = self._validate_references_uniqueness(references_data)
        validation_errors.extend(reference_errors)

        if validation_errors:
            msg = f"Validation errors: {'; '.join(validation_errors)}"
            raise ValueError(msg)

        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.create(
            data=ThesisCreateData(
                title=thesis_data.title,
                content=thesis_data.content,
                user_id=user_id,
                authors_data=authors_data,
                keywords_data=keywords_data,
                references_data=references_data,
            ),
        )

        return PydanticThesis.model_validate(db_thesis)

    async def get_all_theses(self, session: AsyncSession) -> list[PydanticThesis]:
        """Retrieves all theses."""
        thesis_repository = ThesisRepository(session=session)
        db_theses = await thesis_repository.get_all()
        return [PydanticThesis.model_validate(thesis) for thesis in db_theses]

    async def get_thesis_by_id(
        self,
        session: AsyncSession,
        thesis_id: UUID,
    ) -> PydanticThesis | None:
        """Retrieves a single thesis by ID."""
        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.get_by_id(thesis_id)
        return PydanticThesis.model_validate(db_thesis) if db_thesis else None

    async def update_thesis(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        update_data: ThesisUpdateData,
    ) -> PydanticThesis | None:
        """Updates a thesis."""
        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.get_by_id(thesis_id)

        if not db_thesis:
            return None

        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(db_thesis, field, value)

        return PydanticThesis.model_validate(db_thesis)

    async def delete_thesis(
        self,
        session: AsyncSession,
        thesis_id: UUID,
    ) -> bool:
        """Deletes a thesis."""
        thesis_repository = ThesisRepository(session=session)
        # 獲取論文以便刪除相關檔案
        existing_thesis = await thesis_repository.get_by_id(thesis_id)
        if not existing_thesis:
            return False

        # 刪除論文相關的所有檔案
        await self._delete_thesis_files(session, thesis_id, existing_thesis)

        # Use system API key for admin operations
        thesis_vector = ThesisVector(config=self.config)  # type: ignore[arg-type]
        await thesis_vector.delete_thesis(thesis_id)

        return await thesis_repository.delete(thesis_id)

    async def get_user_theses(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> list[PydanticThesis]:
        """Retrieves all theses for a specific user."""
        thesis_repository = ThesisRepository(session=session)
        db_theses = await thesis_repository.get_by_user_id(user_id)

        # analysis_task is now eagerly loaded via selectinload in repository
        return [PydanticThesis.model_validate(db_thesis) for db_thesis in db_theses]

    async def get_user_thesis_by_id(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
    ) -> PydanticThesis | None:
        """Retrieves a single thesis by ID for a specific user."""
        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.get_by_id_and_user(thesis_id, user_id)

        if not db_thesis:
            return None

        # analysis_task is now eagerly loaded via selectinload in repository
        return PydanticThesis.model_validate(db_thesis)

    async def update_user_thesis(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        thesis_data: ThesisUpdateRequest,
        user_id: UUID,
        api_key: str,
    ) -> PydanticThesis | None:
        """Updates a thesis for a specific user with validation."""
        thesis_repository = ThesisRepository(session=session)
        existing_thesis = await thesis_repository.get_by_id_and_user(
            thesis_id,
            user_id,
        )
        if not existing_thesis:
            return None

        # Convert Request to Repository format with validation
        update_data = await self._validate_and_prepare_update_data(
            thesis_id,
            thesis_data,
        )

        updated_db_thesis = await thesis_repository.update(data=update_data)
        if not updated_db_thesis:
            return None

        # 更新向量資料庫
        try:
            # Create user-specific ThesisVector instance
            thesis_vector = ThesisVector(config=self.config, api_key=api_key)  # type: ignore[arg-type]
            pydantic_thesis = PydanticThesis.model_validate(updated_db_thesis)
            await thesis_vector.add_thesis(pydantic_thesis)
        except Exception as e:
            logger.error("Failed to update thesis vector data: %s", e)

        return PydanticThesis.model_validate(updated_db_thesis)

    async def delete_user_thesis(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
        api_key: str,
    ) -> bool:
        """Deletes a thesis for a specific user."""
        thesis_repository = ThesisRepository(session=session)
        existing_thesis = await thesis_repository.get_by_id_and_user(
            thesis_id,
            user_id,
        )
        if not existing_thesis:
            return False

        await self._delete_thesis_files(session, thesis_id, existing_thesis)

        # Create user-specific ThesisVector instance
        thesis_vector = ThesisVector(config=self.config, api_key=api_key)  # type: ignore[arg-type]
        await thesis_vector.delete_thesis(thesis_id)

        return await thesis_repository.delete(thesis_id)

    async def update_user_thesis_format(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        format_data: dict[str, Any],
        user_id: UUID,
    ) -> PydanticThesisFormat | None:
        """Updates format settings for a specific user's thesis."""
        thesis_repository = ThesisRepository(session=session)
        existing_thesis = await thesis_repository.get_by_id_and_user(
            thesis_id,
            user_id,
        )
        if not existing_thesis:
            return None

        updated_format = await thesis_repository.update_format_settings(
            thesis_id,
            format_data,
        )
        if not updated_format:
            return None

        return PydanticThesisFormat.model_validate(updated_format)

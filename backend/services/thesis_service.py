from typing import List, Optional
from uuid import UUID

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

from models import AuthorCreate, KeywordCreate, ReferenceCreate
from models import Thesis as PydanticThesis
from models import ThesisCreate
from models import ThesisFormat as PydanticThesisFormat
from models import ThesisUpdate
from models.db import Thesis
from repositories.image_repository import ImageRepository
from repositories.thesis_repository import ThesisRepository
from services.base_service import BaseService
from services.file_service import FileService
from utils.thesis_vector import ThesisVector


class ThesisService(BaseService):
    """Service layer for managing thesis data."""

    def __init__(self, thesis_vector: ThesisVector):
        super().__init__()
        self.file_service = FileService()
        self.thesis_vector = thesis_vector

    def _deduplicate_authors(self, authors: List[AuthorCreate]) -> None:
        """去除重複作者"""
        seen_names = set()
        unique_authors = []

        for author in authors:
            name_key = author.name.strip().lower()
            if name_key not in seen_names and name_key:
                seen_names.add(name_key)
                unique_authors.append(author)

        authors[:] = unique_authors

    def _deduplicate_keywords(self, keywords: List[KeywordCreate]) -> None:
        """去除重複關鍵字"""
        seen_names = set()
        unique_keywords = []

        for keyword in keywords:
            name_key = keyword.name.strip().lower()
            if name_key not in seen_names and name_key:
                seen_names.add(name_key)
                unique_keywords.append(keyword)

        keywords[:] = unique_keywords

    def _deduplicate_references(self, references: List[ReferenceCreate]) -> None:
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

    def _cleanup_thesis_data(self, thesis_data: ThesisCreate) -> None:
        """清理論文數據，去重和驗證"""
        if not thesis_data.title or not thesis_data.title.strip():
            thesis_data.title = "學術論文"

        self._deduplicate_authors(thesis_data.authors)
        self._deduplicate_keywords(thesis_data.keywords)
        self._deduplicate_references(thesis_data.references)

    async def create_thesis(
        self, db_session: AsyncSession, thesis_data: ThesisCreate, user_id: UUID
    ) -> PydanticThesis:
        """Creates a new thesis with validation."""
        repo = ThesisRepository(db_session)

        # 清理和去重論文數據
        self._cleanup_thesis_data(thesis_data)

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

        await self.thesis_vector.add_thesis(db_thesis)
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

        # Prepare update data - title is now required for PUT semantics
        update_kwargs = {
            "title": thesis_data.title,  # Required field
        }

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

        # 獲取論文以便刪除相關檔案
        existing_thesis = await repo.get_by_id(thesis_id)
        if not existing_thesis:
            return False

        # 獲取論文相關的所有圖片並刪除實體檔案
        image_repo = ImageRepository(db_session)
        images = await image_repo.get_by_thesis_id(thesis_id)

        # 刪除所有相關圖片檔案
        for image in images:
            try:
                await self.file_service.delete_image(image.path)
            except Exception as e:
                # 記錄錯誤但不中斷刪除流程
                print(f"Failed to delete image file {image.path}: {e}")

        # 刪除相關的PDF檔案
        if existing_thesis.pdf_path:
            try:
                from services.pdf_converter import PdfConverter

                pdf_converter = PdfConverter()
                pdf_converter.delete_pdf_file(existing_thesis.pdf_path)
            except Exception as e:
                # 記錄錯誤但不中斷刪除流程
                print(f"Failed to delete PDF file {existing_thesis.pdf_path}: {e}")

        await self.thesis_vector.delete_thesis(thesis_id)

        # 刪除論文記錄（會自動級聯刪除相關的圖片、作者、關鍵字、參考文獻等記錄）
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

        # Prepare update data - title is now required for PUT semantics
        update_kwargs = {
            "title": thesis_data.title,  # Required field
        }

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

        # 更新論文資料
        updated_db_thesis = await repo.update(thesis_id, **update_kwargs)
        if not updated_db_thesis:
            return None

        await self.thesis_vector.add_thesis(updated_db_thesis)

        return PydanticThesis.from_orm(updated_db_thesis)

    async def delete_user_thesis(
        self, thesis_id: UUID, user_id: UUID, db_session: AsyncSession
    ) -> bool:
        """Deletes a thesis for a specific user."""
        repo = ThesisRepository(db_session)

        # First check if the thesis belongs to the user
        existing_thesis = await repo.get_by_id_and_user(thesis_id, user_id)
        if not existing_thesis:
            return False

        # 獲取論文相關的所有圖片並刪除實體檔案
        image_repo = ImageRepository(db_session)
        images = await image_repo.get_by_thesis_id(thesis_id)

        # 刪除所有相關圖片檔案
        for image in images:
            try:
                await self.file_service.delete_image(image.path)
            except Exception as e:
                # 記錄錯誤但不中斷刪除流程
                print(f"Failed to delete image file {image.path}: {e}")

        # 刪除相關的PDF檔案
        if existing_thesis.pdf_path:
            try:
                from services.pdf_converter import PdfConverter

                pdf_converter = PdfConverter()
                pdf_converter.delete_pdf_file(existing_thesis.pdf_path)
            except Exception as e:
                # 記錄錯誤但不中斷刪除流程
                print(f"Failed to delete PDF file {existing_thesis.pdf_path}: {e}")

        # 刪除論文記錄（會自動級聯刪除相關的圖片、作者、關鍵字、參考文獻等記錄）
        return await repo.delete(thesis_id)

    async def update_user_thesis_format(
        self,
        thesis_id: UUID,
        format_data: dict,
        user_id: UUID,
        db_session: AsyncSession,
    ) -> Optional[PydanticThesisFormat]:
        """Updates format settings for a specific user's thesis."""
        repo = ThesisRepository(db_session)

        # First check if the thesis belongs to the user
        existing_thesis = await repo.get_by_id_and_user(thesis_id, user_id)
        if not existing_thesis:
            return None

        # Update format settings
        updated_format = await repo.update_format_settings(thesis_id, format_data)
        if not updated_format:
            return None

        return PydanticThesisFormat.from_orm(updated_format)

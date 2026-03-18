from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from models import (
    ThesisCreateData,
    ThesisCreateRequest,
    ThesisMetadataResponse,
    ThesisMetadataUpdateData,
    ThesisMetadataUpdateRequest,
    ThesisResponse,
    ThesisSettingsResponse,
    ThesisSettingsUpdateData,
    ThesisSettingsUpdateRequest,
    ThesisUpdateData,
    ThesisUpdateRequest,
)
from repositories.image_repository import ImageRepository
from repositories.thesis_repository import ThesisRepository
from services.user_config_service import UserConfigService
from utils import Config, FileUtil
from utils.logging_config import get_logger
from utils.thesis_vector import ThesisVector

logger = get_logger(__name__)


class ThesisService:
    def __init__(self, config: Config, user_config_service: UserConfigService):
        self.config = config
        self._user_config_service = user_config_service

    async def _delete_thesis_files(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        thesis: Any,
    ) -> None:
        image_repository = ImageRepository(session=session)
        images = await image_repository.get_by_thesis_id(thesis_id)
        for image in images:
            try:
                FileUtil.delete_file(image.path)
            except Exception:
                logger.exception(
                    "thesis_image_file_delete_failed",
                    image_path=image.path,
                )

        # Delete PDF file
        if thesis.pdf_path:
            try:
                FileUtil.delete_file(FileUtil.get_absolute_path(thesis.pdf_path))
            except Exception:
                logger.exception(
                    "thesis_pdf_file_delete_failed",
                    pdf_path=thesis.pdf_path,
                )

    async def _prepare_update_data(
        self,
        thesis_id: UUID,
        thesis_data: ThesisUpdateRequest,
    ) -> ThesisUpdateData:
        data_dict = thesis_data.model_dump()
        data_dict["thesis_id"] = thesis_id
        return ThesisUpdateData.model_validate(data_dict)

    async def create_thesis(
        self,
        session: AsyncSession,
        thesis_data: ThesisCreateRequest,
        user_id: UUID,
    ) -> ThesisResponse:
        data_dict = thesis_data.model_dump()
        data_dict["user_id"] = user_id

        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.create(
            data=ThesisCreateData.model_validate(data_dict),
        )

        return ThesisResponse.model_validate(db_thesis)

    async def get_all_theses(self, session: AsyncSession) -> list[ThesisResponse]:
        """Retrieves all theses."""
        thesis_repository = ThesisRepository(session=session)
        db_theses = await thesis_repository.get_all()
        return [ThesisResponse.model_validate(thesis) for thesis in db_theses]

    async def get_thesis_by_id(
        self,
        session: AsyncSession,
        thesis_id: UUID,
    ) -> ThesisResponse | None:
        """Retrieves a single thesis by ID."""
        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.get_by_id(thesis_id)
        return ThesisResponse.model_validate(db_thesis) if db_thesis else None

    async def update_thesis(
        self,
        session: AsyncSession,
        update_data: ThesisUpdateData,
    ) -> ThesisResponse:
        """Updates a thesis."""
        thesis_repository = ThesisRepository(session=session)
        updated_db_thesis = await thesis_repository.update(update_data)

        if not updated_db_thesis:
            raise HTTPException(status_code=500, detail="Failed to update thesis")

        return ThesisResponse.model_validate(updated_db_thesis)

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

        thesis_vector = ThesisVector()
        await thesis_vector.delete_thesis(thesis_id)

        return await thesis_repository.delete(thesis_id)

    async def get_user_theses(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> list[ThesisResponse]:
        """Retrieves all theses for a specific user."""
        thesis_repository = ThesisRepository(session=session)
        db_theses = await thesis_repository.get_by_user_id(user_id)

        # analysis_task is now eagerly loaded via selectinload in repository
        return [ThesisResponse.model_validate(db_thesis) for db_thesis in db_theses]

    async def get_user_thesis_by_id(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ThesisResponse:
        """Retrieves a single thesis by ID for a specific user."""
        thesis_repository = ThesisRepository(session=session)
        db_thesis = await thesis_repository.get_by_id_and_user(thesis_id, user_id)

        if not db_thesis:
            raise HTTPException(status_code=404, detail="Thesis not found")

        # analysis_task is now eagerly loaded via selectinload in repository
        return ThesisResponse.model_validate(db_thesis)

    async def update_user_thesis(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        thesis_data: ThesisUpdateRequest,
        user_id: UUID,
    ) -> ThesisResponse | None:
        """Updates a thesis for a specific user with validation."""
        thesis_repository = ThesisRepository(session=session)
        existing_thesis = await thesis_repository.get_by_id_and_user(
            thesis_id,
            user_id,
        )
        if not existing_thesis:
            return None

        update_data = await self._prepare_update_data(
            thesis_id,
            thesis_data,
        )

        updated_db_thesis = await thesis_repository.update(data=update_data)
        if not updated_db_thesis:
            return None

        user_config = await self._user_config_service.get_or_create_config(
            session,
            user_id,
        )

        try:
            thesis_vector = ThesisVector(
                provider_config=user_config.provider_config,
            )
            pydantic_thesis = ThesisResponse.model_validate(updated_db_thesis)
            await thesis_vector.add_thesis(pydantic_thesis)
        except Exception:
            logger.exception("thesis_vector_update_failed")

        return ThesisResponse.model_validate(updated_db_thesis)

    async def delete_user_thesis(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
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

        thesis_vector = ThesisVector()
        await thesis_vector.delete_thesis(thesis_id)

        return await thesis_repository.delete(thesis_id)

    async def update_user_thesis_settings(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        settings_data: ThesisSettingsUpdateRequest,
        user_id: UUID,
    ) -> ThesisSettingsResponse | None:
        """Updates settings for a specific user's thesis."""
        thesis_repository = ThesisRepository(session=session)
        existing_thesis = await thesis_repository.get_by_id_and_user(
            thesis_id,
            user_id,
        )
        if not existing_thesis:
            return None

        data_dict = settings_data.model_dump()
        data_dict["thesis_id"] = thesis_id
        update_data = ThesisSettingsUpdateData.model_validate(data_dict)

        updated = await thesis_repository.update_thesis_settings(update_data)
        if not updated:
            return None

        return ThesisSettingsResponse.model_validate(updated)

    async def update_user_thesis_metadata(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        metadata_data: ThesisMetadataUpdateRequest,
        user_id: UUID,
    ) -> ThesisMetadataResponse | None:
        """Updates metadata for a specific user's thesis."""
        thesis_repository = ThesisRepository(session=session)
        existing_thesis = await thesis_repository.get_by_id_and_user(
            thesis_id,
            user_id,
        )
        if not existing_thesis:
            return None

        data_dict = metadata_data.model_dump()
        data_dict["thesis_id"] = thesis_id
        update_data = ThesisMetadataUpdateData.model_validate(data_dict)

        updated = await thesis_repository.update_thesis_metadata(update_data)
        if not updated:
            return None

        return ThesisMetadataResponse.model_validate(updated)

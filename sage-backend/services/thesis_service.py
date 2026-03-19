from uuid import UUID

from exceptions.exceptions import NotFoundError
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
from models.db import Thesis
from services.user_config_service import UserConfigService
from uow import UnitOfWork
from utils import Config, FileUtil
from utils.logging_config import get_logger
from utils.thesis_vector import ThesisVector

logger = get_logger(__name__)


class ThesisService:
    def __init__(
        self,
        uow: UnitOfWork,
        config: Config,
        user_config_service: UserConfigService,
    ):
        self._uow = uow
        self._config = config
        self._user_config_service = user_config_service

    async def _delete_thesis_files(
        self,
        thesis_id: UUID,
        thesis: Thesis,
    ) -> None:
        images = await self._uow.images.get_by_thesis_id(thesis_id)

        for image in images:
            try:
                FileUtil.delete_file(image.path)
            except Exception:
                logger.exception(
                    "thesis_image_file_delete_failed",
                    image_path=image.path,
                )

        if thesis.pdf_path:
            try:
                FileUtil.delete_file(FileUtil.get_absolute_path(thesis.pdf_path))
            except Exception:
                logger.exception(
                    "thesis_pdf_file_delete_failed",
                    pdf_path=thesis.pdf_path,
                )

    async def create_thesis(
        self,
        thesis_data: ThesisCreateRequest,
        user_id: UUID,
    ) -> ThesisResponse:
        db_thesis = await self._uow.theses.create(
            data=ThesisCreateData.model_validate(
                {**thesis_data.model_dump(), "user_id": user_id},
            ),
        )

        return ThesisResponse.model_validate(db_thesis)

    async def update_thesis(
        self,
        update_data: ThesisUpdateData,
    ) -> ThesisResponse:
        updated_db_thesis = await self._uow.theses.update(update_data)

        if not updated_db_thesis:
            raise NotFoundError(resource="Thesis")

        return ThesisResponse.model_validate(updated_db_thesis)

    async def get_user_theses(
        self,
        user_id: UUID,
    ) -> list[ThesisResponse]:
        db_theses = await self._uow.theses.get_by_user_id(user_id)

        return [ThesisResponse.model_validate(db_thesis) for db_thesis in db_theses]

    async def get_user_thesis_by_id(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> ThesisResponse:
        db_thesis = await self._uow.theses.get_by_id_and_user(thesis_id, user_id)

        if not db_thesis:
            raise NotFoundError(resource="Thesis")

        return ThesisResponse.model_validate(db_thesis)

    async def update_user_thesis(
        self,
        thesis_id: UUID,
        thesis_data: ThesisUpdateRequest,
        user_id: UUID,
    ) -> ThesisResponse:
        existing_thesis = await self._uow.theses.get_by_id_and_user(
            thesis_id,
            user_id,
        )

        if not existing_thesis:
            raise NotFoundError(resource="Thesis")

        update_data = ThesisUpdateData.model_validate(
            {**thesis_data.model_dump(), "thesis_id": thesis_id},
        )

        updated_db_thesis = await self._uow.theses.update(data=update_data)
        if not updated_db_thesis:
            raise NotFoundError(resource="Thesis")

        user_config = await self._user_config_service.get_or_create_config(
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
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        existing_thesis = await self._uow.theses.get_by_id_and_user(
            thesis_id,
            user_id,
        )

        if not existing_thesis:
            raise NotFoundError(resource="Thesis")

        await self._delete_thesis_files(thesis_id, existing_thesis)

        thesis_vector = ThesisVector()
        await thesis_vector.delete_thesis(thesis_id)

        await self._uow.theses.delete(thesis_id)

    async def update_user_thesis_settings(
        self,
        thesis_id: UUID,
        settings_data: ThesisSettingsUpdateRequest,
        user_id: UUID,
    ) -> ThesisSettingsResponse:
        existing_thesis = await self._uow.theses.get_by_id_and_user(
            thesis_id,
            user_id,
        )
        if not existing_thesis:
            raise NotFoundError(resource="Thesis")

        update_data = ThesisSettingsUpdateData.model_validate(
            {**settings_data.model_dump(), "thesis_id": thesis_id},
        )

        updated = await self._uow.theses.update_thesis_settings(update_data)
        if not updated:
            raise NotFoundError(resource="Thesis settings")

        return ThesisSettingsResponse.model_validate(updated)

    async def update_user_thesis_metadata(
        self,
        thesis_id: UUID,
        metadata_data: ThesisMetadataUpdateRequest,
        user_id: UUID,
    ) -> ThesisMetadataResponse:
        existing_thesis = await self._uow.theses.get_by_id_and_user(
            thesis_id,
            user_id,
        )
        if not existing_thesis:
            raise NotFoundError(resource="Thesis")

        update_data = ThesisMetadataUpdateData.model_validate(
            {**metadata_data.model_dump(), "thesis_id": thesis_id},
        )

        updated = await self._uow.theses.update_thesis_metadata(update_data)
        if not updated:
            raise NotFoundError(resource="Thesis metadata")

        return ThesisMetadataResponse.model_validate(updated)

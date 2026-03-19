from uuid import UUID

from fastapi import UploadFile
from pydantic import TypeAdapter
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exceptions import NotFoundError, PermissionDeniedError
from models.db import Image as DBImage
from models.image import (
    ImageCreateData,
    ImageCreateRequest,
    ImageResponse,
    ImageUpdateData,
    ImageUpdateRequest,
)
from repositories.image_repository import ImageRepository
from repositories.thesis_repository import ThesisRepository
from utils.file_util import FileUtil

image_list_adapter = TypeAdapter(list[ImageResponse])


class ImageService:
    async def create_image(
        self,
        db_session: AsyncSession,
        image_data: ImageCreateRequest,
        file: UploadFile,
        user_id: UUID,
    ) -> ImageResponse:
        await self._verify_thesis_ownership(db_session, image_data.thesis_id, user_id)

        url = await FileUtil.save_uploaded_image(file)

        try:
            repo_data = ImageCreateData(
                alt=image_data.alt,
                path=url,
                thesis_id=image_data.thesis_id,
            )

            image_repo = ImageRepository(db_session)
            db_image = await image_repo.create(repo_data)

            return ImageResponse.model_validate(db_image)
        except Exception:
            FileUtil.delete_file(url)
            raise

    async def get_images_by_thesis(
        self,
        db_session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
    ) -> list[ImageResponse]:
        await self._verify_thesis_ownership(db_session, thesis_id, user_id)

        image_repo = ImageRepository(db_session)
        db_images = await image_repo.get_by_thesis_id(thesis_id)

        return image_list_adapter.validate_python(db_images)

    async def get_image_by_id(
        self,
        db_session: AsyncSession,
        image_id: UUID,
        user_id: UUID,
    ) -> ImageResponse:
        db_image = await self._get_image_with_ownership_check(
            db_session,
            image_id,
            user_id,
        )

        return ImageResponse.model_validate(db_image)

    async def update_image(
        self,
        db_session: AsyncSession,
        image_id: UUID,
        image_data: ImageUpdateRequest,
        user_id: UUID,
    ) -> ImageResponse:
        await self._get_image_with_ownership_check(
            db_session,
            image_id,
            user_id,
        )

        repo_data = ImageUpdateData(
            image_id=image_id,
            alt=image_data.alt,
        )

        image_repo = ImageRepository(db_session)
        updated_db_image = await image_repo.update(repo_data)

        if not updated_db_image:
            raise NotFoundError(resource="Image")

        return ImageResponse.model_validate(updated_db_image)

    async def delete_image(
        self,
        db_session: AsyncSession,
        image_id: UUID,
        user_id: UUID,
    ) -> None:
        db_image = await self._get_image_with_ownership_check(
            db_session,
            image_id,
            user_id,
        )

        FileUtil.delete_file(db_image.path)

        image_repo = ImageRepository(db_session)
        await image_repo.delete(image_id)

    async def _verify_thesis_ownership(
        self,
        db_session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        thesis_repo = ThesisRepository(db_session)
        exists = await thesis_repo.exists_by_id_and_user(thesis_id, user_id)

        if not exists:
            raise PermissionDeniedError(message="Thesis not found or access denied")

    async def _get_image_with_ownership_check(
        self,
        db_session: AsyncSession,
        image_id: UUID,
        user_id: UUID,
    ) -> DBImage:
        image_repo = ImageRepository(db_session)
        db_image = await image_repo.get_by_id(image_id)

        if not db_image:
            raise NotFoundError(resource="Image")

        await self._verify_thesis_ownership(
            db_session,
            db_image.thesis_id,
            user_id,
        )

        return db_image

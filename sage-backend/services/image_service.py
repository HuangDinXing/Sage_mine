from uuid import UUID

from fastapi import UploadFile
from pydantic import TypeAdapter

from core.uow import UnitOfWork
from exceptions.exceptions import NotFoundError, PermissionDeniedError
from models import Image as DBImage
from schemas.image import (
    ImageCreateData,
    ImageCreateRequest,
    ImageResponse,
    ImageUpdateData,
    ImageUpdateRequest,
)
from utils.file_util import FileUtil

image_list_adapter = TypeAdapter(list[ImageResponse])


class ImageService:
    def __init__(self, uow: UnitOfWork):
        self._uow = uow

    async def create_image(
        self,
        image_data: ImageCreateRequest,
        file: UploadFile,
        user_id: UUID,
    ) -> ImageResponse:
        await self._verify_thesis_ownership(image_data.thesis_id, user_id)

        url = await FileUtil.save_uploaded_image(file)

        try:
            repo_data = ImageCreateData(
                alt=image_data.alt,
                path=url,
                thesis_id=image_data.thesis_id,
            )

            db_image = await self._uow.images.create(repo_data)

            return ImageResponse.model_validate(db_image)
        except Exception:
            FileUtil.delete_file(url)
            raise

    async def get_images_by_thesis(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> list[ImageResponse]:
        await self._verify_thesis_ownership(thesis_id, user_id)

        db_images = await self._uow.images.get_by_thesis_id(thesis_id)

        return image_list_adapter.validate_python(db_images)

    async def get_image_by_id(
        self,
        image_id: UUID,
        user_id: UUID,
    ) -> ImageResponse:
        db_image = await self._get_image_with_ownership_check(
            image_id,
            user_id,
        )

        return ImageResponse.model_validate(db_image)

    async def update_image(
        self,
        image_id: UUID,
        image_data: ImageUpdateRequest,
        user_id: UUID,
    ) -> ImageResponse:
        await self._get_image_with_ownership_check(
            image_id,
            user_id,
        )

        repo_data = ImageUpdateData(
            image_id=image_id,
            alt=image_data.alt,
        )

        updated_db_image = await self._uow.images.update(repo_data)

        if not updated_db_image:
            raise NotFoundError(resource="Image")

        return ImageResponse.model_validate(updated_db_image)

    async def delete_image(
        self,
        image_id: UUID,
        user_id: UUID,
    ) -> None:
        db_image = await self._get_image_with_ownership_check(
            image_id,
            user_id,
        )

        FileUtil.delete_file(db_image.path)

        await self._uow.images.delete(image_id)

    async def _verify_thesis_ownership(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        exists = await self._uow.theses.exists_by_id_and_user(thesis_id, user_id)

        if not exists:
            raise PermissionDeniedError(message="Thesis not found or access denied")

    async def _get_image_with_ownership_check(
        self,
        image_id: UUID,
        user_id: UUID,
    ) -> DBImage:
        db_image = await self._uow.images.get_by_id(image_id)

        if not db_image:
            raise NotFoundError(resource="Image")

        await self._verify_thesis_ownership(
            db_image.thesis_id,
            user_id,
        )

        return db_image

from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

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
from utils.config import Config
from utils.file_util import FileUtil


class ImageService:
    def __init__(self, config: Config):
        self.config = config

    async def create_image(
        self,
        db_session: AsyncSession,
        image_data: ImageCreateRequest,
        file: UploadFile,
        user_id: UUID,
    ) -> ImageResponse:
        thesis_repo = ThesisRepository(db_session)
        thesis = await thesis_repo.get_by_id_and_user(image_data.thesis_id, user_id)
        if not thesis:
            msg = "Thesis not found or access denied"
            raise ValueError(msg)

        url = await FileUtil.save_uploaded_image(file, self.config)

        try:
            # 轉換為 Repository 層格式
            repo_data = ImageCreateData(
                alt=image_data.alt,
                path=url,
                thesis_id=image_data.thesis_id,
            )

            image_repo = ImageRepository(db_session)
            db_image = await image_repo.create(repo_data)
            return self._wrap_db_image(db_image)
        except Exception:
            # Cleanup on failure
            FileUtil.delete_file(url)
            raise

    async def get_images_by_thesis(
        self,
        db_session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
    ) -> list[ImageResponse]:
        if not await self._verify_thesis_ownership(db_session, thesis_id, user_id):
            msg = "Thesis not found or access denied"
            raise ValueError(msg)

        image_repo = ImageRepository(db_session)
        db_images = await image_repo.get_by_thesis_id(thesis_id)
        return [self._wrap_db_image(img) for img in db_images]

    async def get_image_by_id(
        self,
        image_id: UUID,
        user_id: UUID,
        db_session: AsyncSession,
    ) -> ImageResponse | None:
        db_image = await self._get_image_with_ownership_check(
            db_session,
            image_id,
            user_id,
        )
        return self._wrap_db_image(db_image) if db_image else None

    async def update_image(
        self,
        image_id: UUID,
        image_data: ImageUpdateRequest,
        user_id: UUID,
        db_session: AsyncSession,
    ) -> ImageResponse | None:
        db_image = await self._get_image_with_ownership_check(
            db_session,
            image_id,
            user_id,
        )
        if not db_image:
            return None

        # 轉換為 Repository 層格式
        repo_data = ImageUpdateData(
            image_id=image_id,
            alt=image_data.alt,
        )

        image_repo = ImageRepository(db_session)
        updated_db_image = await image_repo.update(repo_data)
        return self._wrap_db_image(updated_db_image) if updated_db_image else None

    async def delete_image(
        self,
        image_id: UUID,
        user_id: UUID,
        db_session: AsyncSession,
    ) -> bool:
        db_image = await self._get_image_with_ownership_check(
            db_session,
            image_id,
            user_id,
        )
        if not db_image:
            return False

        # Delete file first
        FileUtil.delete_file(db_image.path)

        # Delete database record
        image_repo = ImageRepository(db_session)
        return await image_repo.delete(image_id)

    async def _verify_thesis_ownership(
        self,
        db_session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
    ) -> bool:
        """Verify that the thesis belongs to the user."""
        thesis_repo = ThesisRepository(db_session)
        thesis = await thesis_repo.get_by_id_and_user(thesis_id, user_id)
        return thesis is not None

    async def _get_image_with_ownership_check(
        self,
        db_session: AsyncSession,
        image_id: UUID,
        user_id: UUID,
    ) -> DBImage | None:
        """Get image and verify thesis ownership."""
        image_repo = ImageRepository(db_session)
        db_image = await image_repo.get_by_id(image_id)

        if not db_image:
            return None

        if not await self._verify_thesis_ownership(
            db_session,
            db_image.thesis_id,
            user_id,
        ):
            return None

        return db_image

    def _wrap_db_image(self, db_image: DBImage) -> ImageResponse:
        return ImageResponse(
            id=db_image.id,
            alt=db_image.alt,
            url=db_image.path,
            thesis_id=db_image.thesis_id,
            created_at=db_image.created_at,
            updated_at=db_image.updated_at,
        )

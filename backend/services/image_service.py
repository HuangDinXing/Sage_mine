from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from models.base import Image as PydanticImage
from models.base import ImageCreate, ImageUpdate
from repositories.image_repository import ImageRepository
from repositories.thesis_repository import ThesisRepository
from services.base_service import BaseService
from services.file_service import FileService


class ImageService(BaseService):
    """Service layer for managing image data."""

    def __init__(self, file_service: FileService | None = None):
        self.file_service = file_service or FileService()

    async def create_image(
        self,
        db_session: AsyncSession,
        image_data: ImageCreate,
        file: UploadFile,
        user_id: UUID,
    ) -> PydanticImage:
        """Creates a new image with file upload."""
        # First verify that the thesis belongs to the user
        thesis_repo = ThesisRepository(db_session)
        thesis = await thesis_repo.get_by_id_and_user(image_data.thesis_id, user_id)
        if not thesis:
            msg = "Thesis not found or access denied"
            raise ValueError(msg)

        # Save the file
        file_path = await self.file_service.save_image(file)

        try:
            # Create image record
            image_repo = ImageRepository(db_session)
            db_image = await image_repo.create(
                alt=image_data.alt, path=file_path, thesis_id=image_data.thesis_id,
            )

            # Convert to Pydantic model with URL
            return self._db_to_pydantic(db_image)
        except Exception as e:
            # If database operation fails, clean up the uploaded file
            await self.file_service.delete_image(file_path)
            raise

    async def get_images_by_thesis(
        self, db_session: AsyncSession, thesis_id: UUID, user_id: UUID,
    ) -> list[PydanticImage]:
        """Retrieves all images for a specific thesis owned by the user."""
        # First verify that the thesis belongs to the user
        thesis_repo = ThesisRepository(db_session)
        thesis = await thesis_repo.get_by_id_and_user(thesis_id, user_id)
        if not thesis:
            msg = "Thesis not found or access denied"
            raise ValueError(msg)

        image_repo = ImageRepository(db_session)
        db_images = await image_repo.get_by_thesis_id(thesis_id)
        return [self._db_to_pydantic(img) for img in db_images]

    async def get_image_by_id(
        self, image_id: UUID, user_id: UUID, db_session: AsyncSession,
    ) -> PydanticImage | None:
        """Retrieves a single image by ID with user permission check."""
        image_repo = ImageRepository(db_session)
        db_image = await image_repo.get_by_id(image_id)

        if not db_image:
            return None

        # Verify that the thesis belongs to the user
        thesis_repo = ThesisRepository(db_session)
        thesis = await thesis_repo.get_by_id_and_user(db_image.thesis_id, user_id)
        if not thesis:
            return None

        return self._db_to_pydantic(db_image)

    async def update_image(
        self,
        image_id: UUID,
        image_data: ImageUpdate,
        user_id: UUID,
        db_session: AsyncSession,
    ) -> PydanticImage | None:
        """Updates an image for the current user."""
        image_repo = ImageRepository(db_session)
        db_image = await image_repo.get_by_id(image_id)

        if not db_image:
            return None

        # Verify that the thesis belongs to the user
        thesis_repo = ThesisRepository(db_session)
        thesis = await thesis_repo.get_by_id_and_user(db_image.thesis_id, user_id)
        if not thesis:
            return None

        # Prepare update data
        update_kwargs = {}
        if image_data.alt is not None:
            update_kwargs["alt"] = image_data.alt

        if not update_kwargs:
            return self._db_to_pydantic(db_image)

        updated_db_image = await image_repo.update(image_id, **update_kwargs)
        return self._db_to_pydantic(updated_db_image) if updated_db_image else None

    async def delete_image(
        self, image_id: UUID, user_id: UUID, db_session: AsyncSession,
    ) -> bool:
        """Deletes an image for the current user."""
        image_repo = ImageRepository(db_session)
        db_image = await image_repo.get_by_id(image_id)

        if not db_image:
            return False

        # Verify that the thesis belongs to the user
        thesis_repo = ThesisRepository(db_session)
        thesis = await thesis_repo.get_by_id_and_user(db_image.thesis_id, user_id)
        if not thesis:
            return False

        # Delete the file first
        await self.file_service.delete_image(db_image.path)

        # Then delete the database record
        return await image_repo.delete(image_id)

    def _db_to_pydantic(self, db_image) -> PydanticImage:
        """Convert database model to Pydantic model with URL conversion."""
        return PydanticImage(
            id=db_image.id,
            alt=db_image.alt,
            url=self.file_service.path_to_url(db_image.path),
            thesis_id=db_image.thesis_id,
            created_at=db_image.created_at,
            updated_at=db_image.updated_at,
        )

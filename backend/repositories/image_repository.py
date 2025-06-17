from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.db import Image


class ImageRepository:
    """Repository for Image database operations."""

    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(self, alt: str, path: str, thesis_id: UUID) -> Image:
        """Create a new image record."""
        db_image = Image(alt=alt, path=path, thesis_id=thesis_id)
        self.db_session.add(db_image)
        await self.db_session.commit()
        await self.db_session.refresh(db_image)
        return db_image

    async def get_by_id(self, image_id: UUID) -> Optional[Image]:
        """Get image by ID."""
        stmt = select(Image).where(Image.id == image_id)
        result = await self.db_session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_thesis_id(self, thesis_id: UUID) -> List[Image]:
        """Get all images for a specific thesis."""
        stmt = (
            select(Image).where(Image.thesis_id == thesis_id).order_by(Image.created_at)
        )
        result = await self.db_session.execute(stmt)
        return result.scalars().all()

    async def get_by_id_and_thesis(
        self, image_id: UUID, thesis_id: UUID
    ) -> Optional[Image]:
        """Get image by ID and thesis ID for permission checking."""
        stmt = select(Image).where(Image.id == image_id, Image.thesis_id == thesis_id)
        result = await self.db_session.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, image_id: UUID, **kwargs) -> Optional[Image]:
        """Update image fields."""
        db_image = await self.get_by_id(image_id)
        if not db_image:
            return None

        for key, value in kwargs.items():
            if hasattr(db_image, key):
                setattr(db_image, key, value)

        await self.db_session.commit()
        await self.db_session.refresh(db_image)
        return db_image

    async def delete(self, image_id: UUID) -> bool:
        """Delete image by ID."""
        db_image = await self.get_by_id(image_id)
        if not db_image:
            return False

        await self.db_session.delete(db_image)
        await self.db_session.commit()
        return True

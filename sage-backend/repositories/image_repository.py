from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import Image


class ImageRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, alt: str, path: str, thesis_id: UUID) -> Image:
        db_image = Image(alt=alt, path=path, thesis_id=thesis_id)
        self.session.add(db_image)
        await self.session.flush()
        await self.session.refresh(db_image)
        return db_image

    async def get_by_id(self, image_id: UUID) -> Image | None:
        stmt = select(Image).where(Image.id == image_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_thesis_id(self, thesis_id: UUID) -> list[Image]:
        stmt = (
            select(Image).where(Image.thesis_id == thesis_id).order_by(Image.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id_and_thesis(
        self,
        image_id: UUID,
        thesis_id: UUID,
    ) -> Image | None:
        stmt = select(Image).where(
            Image.id == image_id,
            Image.thesis_id == thesis_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, image_id: UUID, **kwargs: Any) -> Image | None:
        stmt = select(Image).where(Image.id == image_id)
        result = await self.session.execute(stmt)
        db_image = result.scalar_one_or_none()

        if not db_image:
            return None

        for key, value in kwargs.items():
            if hasattr(db_image, key):
                setattr(db_image, key, value)

        await self.session.flush()
        await self.session.refresh(db_image)
        return db_image

    async def delete(self, image_id: UUID) -> bool:
        stmt = select(Image).where(Image.id == image_id)
        result = await self.session.execute(stmt)
        db_image = result.scalar_one_or_none()

        if not db_image:
            return False

        await self.session.delete(db_image)
        return True

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import Image
from models.image import ImageCreateData, ImageUpdateData


class ImageRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ImageCreateData) -> Image:
        db_image = Image(
            alt=data.alt,
            path=data.path,
            thesis_id=data.thesis_id,
        )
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

    async def update(self, data: ImageUpdateData) -> Image | None:
        stmt = select(Image).where(Image.id == data.image_id)
        result = await self.session.execute(stmt)
        db_image = result.scalar_one_or_none()

        if not db_image:
            return None

        db_image.alt = data.alt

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

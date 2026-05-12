from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import insert as sqlalchemy_insert
from sqlalchemy import select
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession

from models import ReviewTask as DBReviewTask
from schemas.review_task import (
    ReviewTaskCreateData,
    ReviewTaskStatus,
    ReviewTaskUpdateData,
)

if TYPE_CHECKING:
    from sqlalchemy.engine import CursorResult


class ReviewTaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ReviewTaskCreateData) -> DBReviewTask:
        stmt = (
            sqlalchemy_insert(DBReviewTask)
            .values(thesis_id=data.thesis_id, status=ReviewTaskStatus.PENDING)
            .returning(DBReviewTask)
        )

        result = await self.session.execute(stmt)

        return result.scalar_one()

    async def get_by_thesis_id(self, thesis_id: UUID) -> DBReviewTask | None:
        result = await self.session.execute(
            select(DBReviewTask).where(DBReviewTask.thesis_id == thesis_id),
        )

        return result.scalar_one_or_none()

    async def get_by_id(self, task_id: UUID) -> DBReviewTask | None:
        return await self.session.get(DBReviewTask, task_id)

    async def list_by_status(
        self,
        status: ReviewTaskStatus,
    ) -> list[DBReviewTask]:
        result = await self.session.execute(
            select(DBReviewTask).where(DBReviewTask.status == status.value),
        )

        return list(result.scalars().all())

    async def update(
        self,
        data: ReviewTaskUpdateData,
    ) -> DBReviewTask | None:
        update_values = data.model_dump(exclude={"thesis_id"})

        stmt = (
            sqlalchemy_update(DBReviewTask)
            .where(DBReviewTask.thesis_id == data.thesis_id)
            .values(**update_values)
            .returning(DBReviewTask)
        )

        result = await self.session.execute(stmt)

        await self.session.flush()

        return result.scalar_one_or_none()

    async def delete_by_thesis_id(self, thesis_id: UUID) -> bool:
        stmt = sqlalchemy_delete(DBReviewTask).where(
            DBReviewTask.thesis_id == thesis_id,
        )

        result: CursorResult[tuple[()]] = await self.session.execute(stmt)  # type: ignore[assignment]

        return (result.rowcount or 0) > 0

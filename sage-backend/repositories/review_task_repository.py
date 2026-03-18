from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import select
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import ReviewTask as DBReviewTask
from models.review_task import ReviewTaskCreateData, ReviewTaskUpdateData

if TYPE_CHECKING:
    from sqlalchemy.engine import CursorResult


class ReviewTaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ReviewTaskCreateData) -> DBReviewTask:
        new_task = DBReviewTask(
            thesis_id=data.thesis_id,
            status="pending",
        )
        self.session.add(new_task)
        await self.session.flush()
        await self.session.refresh(new_task)
        return new_task

    async def get_by_thesis_id(self, thesis_id: UUID) -> DBReviewTask | None:
        result = await self.session.execute(
            select(DBReviewTask).where(DBReviewTask.thesis_id == thesis_id),
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, task_id: UUID) -> DBReviewTask | None:
        result = await self.session.execute(
            select(DBReviewTask).where(DBReviewTask.id == task_id),
        )
        return result.scalar_one_or_none()

    async def update_status(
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
        return bool(result.rowcount and result.rowcount > 0)

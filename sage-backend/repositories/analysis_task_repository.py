from typing import Any
from uuid import UUID

from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from models.db import AnalysisTask as DBAnalysisTask


class AnalysisTaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, thesis_id: UUID) -> DBAnalysisTask:
        new_task = DBAnalysisTask(
            thesis_id=thesis_id,
            status="pending",
        )
        self.session.add(new_task)
        await self.session.flush()
        await self.session.refresh(new_task)
        return new_task

    async def get_by_thesis_id(self, thesis_id: UUID) -> DBAnalysisTask | None:
        result = await self.session.execute(
            select(DBAnalysisTask).filter(DBAnalysisTask.thesis_id == thesis_id),
        )
        return result.scalars().first()

    async def get_by_id(self, task_id: UUID) -> DBAnalysisTask | None:
        result = await self.session.execute(
            select(DBAnalysisTask).filter(DBAnalysisTask.id == task_id),
        )
        return result.scalars().first()

    async def update_status(
        self,
        thesis_id: UUID,
        status: str,
        result: str | None = None,
        error_message: str | None = None,
    ) -> DBAnalysisTask | None:
        update_values: dict[str, Any] = {
            "status": status,
            "result": result,
            "error_message": error_message,
        }

        stmt = (
            sqlalchemy_update(DBAnalysisTask)
            .where(DBAnalysisTask.thesis_id == thesis_id)
            .values(**update_values)
        )
        await self.session.execute(stmt)
        await self.session.flush()

        return await self.get_by_thesis_id(thesis_id)

    async def delete_by_thesis_id(self, thesis_id: UUID) -> bool:
        task = await self.get_by_thesis_id(thesis_id)
        if task is None:
            return False

        await self.session.delete(task)
        await self.session.flush()
        return True

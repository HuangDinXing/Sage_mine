from uuid import UUID

from sqlalchemy import select
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import Affiliation
from models.user import AffiliationCreateData, AffiliationUpdateData


class AffiliationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> Affiliation | None:
        result = await self.session.execute(
            select(Affiliation).where(Affiliation.user_id == user_id),
        )
        return result.scalar_one_or_none()

    async def create(self, data: AffiliationCreateData) -> Affiliation:
        affiliation = Affiliation(
            user_id=data.user_id,
            institution=data.institution,
            college=data.college,
            department=data.department,
            student_id=data.student_id,
        )
        self.session.add(affiliation)
        await self.session.flush()
        await self.session.refresh(affiliation)
        return affiliation

    async def update(self, data: AffiliationUpdateData) -> Affiliation | None:
        stmt = (
            sqlalchemy_update(Affiliation)
            .where(Affiliation.id == data.affiliation_id)
            .values(**data.model_dump(exclude={"affiliation_id"}))
            .returning(Affiliation)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.scalar_one_or_none()

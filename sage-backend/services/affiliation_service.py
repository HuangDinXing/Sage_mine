from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exceptions import NotFoundError
from models.user import (
    AffiliationCreateData,
    AffiliationResponse,
    AffiliationUpdateData,
    AffiliationUpdateRequest,
)
from repositories.affiliation_repository import AffiliationRepository


class AffiliationService:
    async def get_affiliation(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> AffiliationResponse:
        repo = AffiliationRepository(session)
        affiliation = await repo.get_by_user_id(user_id)
        if affiliation is None:
            raise NotFoundError(resource="affiliation")
        return AffiliationResponse.model_validate(affiliation)

    async def upsert_affiliation(
        self,
        session: AsyncSession,
        user_id: UUID,
        request: AffiliationUpdateRequest,
    ) -> AffiliationResponse:
        repo = AffiliationRepository(session)
        existing = await repo.get_by_user_id(user_id)

        if existing is None:
            create_data = AffiliationCreateData(
                user_id=user_id,
                institution=request.institution,
                college=request.college,
                department=request.department,
                student_id=request.student_id,
            )
            affiliation = await repo.create(create_data)
        else:
            update_data = AffiliationUpdateData(
                affiliation_id=existing.id,
                institution=request.institution,
                college=request.college,
                department=request.department,
                student_id=request.student_id,
            )
            affiliation = await repo.update(update_data)

        return AffiliationResponse.model_validate(affiliation)

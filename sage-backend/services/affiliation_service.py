from uuid import UUID

from core.uow import UnitOfWork
from exceptions.exceptions import NotFoundError
from schemas.user import (
    AffiliationCreateData,
    AffiliationResponse,
    AffiliationUpdateData,
    AffiliationUpdateRequest,
)


class AffiliationService:
    def __init__(self, uow: UnitOfWork):
        self._uow = uow

    async def get_affiliation(
        self,
        user_id: UUID,
    ) -> AffiliationResponse:
        affiliation = await self._uow.affiliations.get_by_user_id(user_id)
        if affiliation is None:
            raise NotFoundError(resource="affiliation")
        return AffiliationResponse.model_validate(affiliation)

    async def upsert_affiliation(
        self,
        user_id: UUID,
        request: AffiliationUpdateRequest,
    ) -> AffiliationResponse:
        existing = await self._uow.affiliations.get_by_user_id(user_id)

        if existing is None:
            create_data = AffiliationCreateData(
                user_id=user_id,
                institution=request.institution,
                college=request.college,
                department=request.department,
                student_id=request.student_id,
            )
            affiliation = await self._uow.affiliations.create(create_data)
        else:
            update_data = AffiliationUpdateData(
                affiliation_id=existing.id,
                institution=request.institution,
                college=request.college,
                department=request.department,
                student_id=request.student_id,
            )

            updated = await self._uow.affiliations.update(update_data)

            if updated is None:
                raise NotFoundError(resource="Affiliation")

            affiliation = updated

        return AffiliationResponse.model_validate(affiliation)

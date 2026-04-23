import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AffiliationUpdateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    institution: str
    college: str
    department: str
    student_id: str | None = None


class AffiliationUpdateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    affiliation_id: UUID
    institution: str
    college: str
    department: str
    student_id: str | None = None


class AffiliationCreateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    institution: str
    college: str
    department: str
    student_id: str | None = None


class AffiliationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    institution: str
    college: str
    department: str
    student_id: str | None = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

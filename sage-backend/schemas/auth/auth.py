"""Authentication-related models."""

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, EmailStr, Field

if TYPE_CHECKING:
    from schemas.user import UserResponse


class Token(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    access_token: str
    refresh_token: str
    token_type: str = Field(default="bearer", frozen=True)
    user: "UserResponse | None" = None


class TokenRefresh(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    refresh_token: str


class PasswordReset(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    email: EmailStr


class PasswordResetConfirm(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token: str
    new_password: str = Field(..., min_length=6)


class TokenRefreshResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    access_token: str
    token_type: str = Field(default="bearer", frozen=True)


class PasswordResetRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message: str
    reset_token: str | None = None


class PasswordResetConfirmResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message: str

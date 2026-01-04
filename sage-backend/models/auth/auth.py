"""Authentication-related models."""

from typing import TYPE_CHECKING

from pydantic import BaseModel, EmailStr, Field

if TYPE_CHECKING:
    from models.user import UserResponse


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = Field(default="bearer", frozen=True)
    user: "UserResponse | None" = None


class TokenRefresh(BaseModel):
    refresh_token: str


class PasswordReset(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6)

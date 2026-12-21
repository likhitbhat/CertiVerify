from datetime import datetime
import re
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from app.models.user import UserRole
from app.schemas.institution import InstitutionResponse


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=255)
    organization: Optional[str] = Field(None, max_length=255)
    role: Optional[UserRole] = UserRole.USER
    institution_id: Optional[int] = None
    designation: Optional[str] = Field(None, max_length=150)
    verification_notes: Optional[str] = Field(None, max_length=500)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError(
                "Password must be at least 8 characters long and contain both letters and numbers."
            )
        return v

    @field_validator("full_name")
    @classmethod
    def sanitize_full_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 characters.")
        return cleaned


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    organization: Optional[str] = None
    institution_id: Optional[int] = None
    approval_status: str = "APPROVED"
    designation: Optional[str] = None
    verification_notes: Optional[str] = None
    is_active: bool
    created_at: datetime
    institution: Optional[InstitutionResponse] = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None

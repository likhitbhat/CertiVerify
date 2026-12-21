from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _validate_http_url(v: Optional[str]) -> Optional[str]:
    if v is None:
        return None
    cleaned = v.strip()
    if not cleaned:
        return None
    if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
        raise ValueError("Website URL must begin with http:// or https://")
    return cleaned


class InstitutionBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=255)
    website: Optional[str] = Field(None, max_length=255)
    country: str = Field("India", min_length=2, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    is_verified: bool = True
    public_key_pem: Optional[str] = None
    contact_email: Optional[str] = Field(None, max_length=255)

    @field_validator("website")
    @classmethod
    def check_website(cls, v: Optional[str]) -> Optional[str]:
        return _validate_http_url(v)


class InstitutionCreate(InstitutionBase):
    pass


class InstitutionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    website: Optional[str] = Field(None, max_length=255)
    country: Optional[str] = Field(None, min_length=2, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    is_verified: Optional[bool] = None
    public_key_pem: Optional[str] = None
    contact_email: Optional[str] = Field(None, max_length=255)

    @field_validator("website")
    @classmethod
    def check_website(cls, v: Optional[str]) -> Optional[str]:
        return _validate_http_url(v)


class InstitutionResponse(InstitutionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime

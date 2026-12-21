from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.schemas.institution import InstitutionResponse
from app.schemas.revocation import RevocationResponse


class TrustedCertificateBase(BaseModel):
    certificate_id: Optional[str] = Field(None, max_length=100)
    student_name: str = Field(..., min_length=2, max_length=255)
    student_email: Optional[str] = Field(None, max_length=255)
    institution_id: int
    course_name: str = Field(..., min_length=2, max_length=255)
    degree_level: str = Field(..., min_length=2, max_length=100)
    graduation_year: int = Field(..., ge=1900, le=2100)
    issue_date: str = Field(..., min_length=4, max_length=50)
    grade_or_marks: Optional[str] = Field(None, max_length=50)
    file_sha256: Optional[str] = Field(None, max_length=64)
    hmac_signature: Optional[str] = Field(None, max_length=64)
    qr_payload: Optional[str] = None
    is_active: bool = True

    @field_validator("certificate_id")
    @classmethod
    def validate_cert_id(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        if len(cleaned) < 2:
            raise ValueError("Certificate ID must be at least 2 characters when provided.")
        return cleaned


class TrustedCertificateCreate(TrustedCertificateBase):
    pass


class TrustedCertificateUpdate(BaseModel):
    student_name: Optional[str] = Field(None, min_length=2, max_length=255)
    student_email: Optional[str] = Field(None, max_length=255)
    course_name: Optional[str] = Field(None, min_length=2, max_length=255)
    degree_level: Optional[str] = Field(None, min_length=2, max_length=100)
    graduation_year: Optional[int] = Field(None, ge=1900, le=2100)
    issue_date: Optional[str] = Field(None, min_length=4, max_length=50)
    grade_or_marks: Optional[str] = Field(None, max_length=50)
    file_sha256: Optional[str] = Field(None, max_length=64)
    qr_payload: Optional[str] = None
    is_active: Optional[bool] = None


class TrustedCertificateResponse(TrustedCertificateBase):
    model_config = ConfigDict(from_attributes=True)

    certificate_id: str
    id: int
    created_at: datetime
    updated_at: datetime
    institution: Optional[InstitutionResponse] = None
    revocation: Optional[RevocationResponse] = None


class CSVImportSummary(BaseModel):
    total_rows: int
    imported_count: int
    skipped_duplicates: int
    errors: List[str]

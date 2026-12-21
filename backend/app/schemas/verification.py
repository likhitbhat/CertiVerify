from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict
from app.models.verification import CheckStatus, VerificationStatus
from app.schemas.ocr import ExtractedCertificateFields


class CheckDetail(BaseModel):
    check_type: str
    check_name: str
    status: CheckStatus
    details: str
    score: float


class VerificationFieldMatch(BaseModel):
    field_name: str
    extracted_value: Optional[str] = None
    trusted_value: Optional[str] = None
    is_match: bool
    similarity_score: float


class VerificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    verification_id: str
    document_id: int
    final_status: VerificationStatus
    confidence_score: float
    verification_timestamp: datetime

    extracted_fields: ExtractedCertificateFields
    trusted_fields: Optional[Dict[str, Any]] = None

    matching_fields: List[VerificationFieldMatch] = []
    mismatching_fields: List[VerificationFieldMatch] = []

    individual_checks: List[CheckDetail] = []
    anomaly_analysis: Dict[str, Any] = {}

    summary: str
    recommendation: str
    missing_evidence: Optional[str] = None
    limitations: str = (
        "Automated verification matches against authorized registered consortium databases. Results are advisory."
    )


class PublicLookupResponse(BaseModel):
    certificate_id: str
    student_name: str
    institution_name: str
    course_name: str
    degree_level: str
    graduation_year: int
    issue_date: str
    is_active: bool
    is_revoked: bool
    revocation_reason: Optional[str] = None
    signature_valid: Optional[bool] = None
    signature_status: str = "NOT_PROVIDED"
    verification_status: VerificationStatus
    status_summary: str

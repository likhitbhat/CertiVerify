from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict
from app.models.verification import VerificationStatus


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    action: str
    target_type: Optional[str] = None
    target_id: Optional[str] = None
    details: str
    ip_address: Optional[str] = None
    created_at: datetime


class VerificationStatusCount(BaseModel):
    status: VerificationStatus
    count: int


class DashboardStatsResponse(BaseModel):
    viewer_role: Optional[str] = None
    total_verifications: int
    verified_count: int
    suspicious_count: int
    unverified_count: int
    invalid_count: int
    total_trusted_certificates: int
    total_institutions: int
    total_revocations: int
    issued_certificates_count: int = 0
    verified_by_me_count: int = 0
    pending_verifiers_count: int = 0
    verified_certificate_numbers: List[str] = []
    recent_verifications: List[Dict[str, Any]] = []
    status_distribution: List[VerificationStatusCount] = []

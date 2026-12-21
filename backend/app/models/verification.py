import enum
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float, Enum, JSON
from sqlalchemy.orm import relationship
from app.database import Base

def _utcnow():
    return datetime.now(timezone.utc)

class VerificationStatus(str, enum.Enum):
    VERIFIED = "VERIFIED"
    SUSPICIOUS = "SUSPICIOUS"
    UNVERIFIED = "UNVERIFIED"
    INVALID = "INVALID"

class CheckStatus(str, enum.Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARNING = "WARNING"
    INCONCLUSIVE = "INCONCLUSIVE"

class VerificationResult(Base):
    __tablename__ = "verification_results"

    id = Column(Integer, primary_key=True, index=True)
    verification_id = Column(String(100), unique=True, index=True, nullable=False)
    document_id = Column(Integer, ForeignKey("uploaded_documents.id", ondelete="CASCADE"), nullable=False)
    trusted_certificate_id = Column(Integer, ForeignKey("trusted_certificates.id", ondelete="SET NULL"), nullable=True)
    
    final_status = Column(Enum(VerificationStatus), index=True, nullable=False)
    confidence_score = Column(Float, default=0.0, nullable=False)
    summary = Column(Text, nullable=False)
    recommendation = Column(Text, nullable=False)
    missing_evidence = Column(Text, nullable=True)
    
    matching_fields = Column(JSON, default=list, nullable=False)
    mismatching_fields = Column(JSON, default=list, nullable=False)
    anomaly_details = Column(JSON, default=dict, nullable=False)
    
    verified_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    created_at = Column(DateTime, default=_utcnow, index=True, nullable=False)

    document = relationship("UploadedDocument", back_populates="verification_results")
    trusted_certificate = relationship("TrustedCertificate", back_populates="verification_results")
    verified_by = relationship("User")
    checks = relationship("VerificationCheck", back_populates="verification_result", cascade="all, delete-orphan")

class VerificationCheck(Base):
    __tablename__ = "verification_checks"

    id = Column(Integer, primary_key=True, index=True)
    verification_result_id = Column(Integer, ForeignKey("verification_results.id", ondelete="CASCADE"), index=True, nullable=False)
    check_type = Column(String(50), nullable=False)  # SHA256_HASH, QR_CODE, METADATA_MATCH, ANOMALY_ANALYSIS, DUPLICATE_CHECK, REVOCATION_STATUS
    check_name = Column(String(100), nullable=False)
    status = Column(Enum(CheckStatus), nullable=False)
    details = Column(Text, nullable=False)
    score = Column(Float, default=1.0, nullable=False)

    verification_result = relationship("VerificationResult", back_populates="checks")


from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base

def _utcnow():
    return datetime.now(timezone.utc)

class TrustedCertificate(Base):
    __tablename__ = "trusted_certificates"

    id = Column(Integer, primary_key=True, index=True)
    certificate_id = Column(String(100), unique=True, index=True, nullable=False)
    student_name = Column(String(255), index=True, nullable=False)
    student_email = Column(String(255), nullable=True)
    institution_id = Column(Integer, ForeignKey("institutions.id", ondelete="RESTRICT"), index=True, nullable=False)
    course_name = Column(String(255), nullable=False)
    degree_level = Column(String(100), nullable=False)
    graduation_year = Column(Integer, index=True, nullable=False)
    issue_date = Column(String(50), nullable=False)
    grade_or_marks = Column(String(50), nullable=True)
    
    file_sha256 = Column(String(64), index=True, nullable=True)
    hmac_signature = Column(String(64), index=True, nullable=True)
    qr_payload = Column(Text, nullable=True)
    issued_by_user_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    institution = relationship("Institution", back_populates="certificates")
    issued_by = relationship("User")
    revocation = relationship("CertificateRevocation", back_populates="certificate", uselist=False)
    verification_results = relationship("VerificationResult", back_populates="trusted_certificate")


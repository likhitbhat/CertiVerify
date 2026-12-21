from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base

def _utcnow():
    return datetime.now(timezone.utc)

class CertificateRevocation(Base):
    __tablename__ = "certificate_revocations"

    id = Column(Integer, primary_key=True, index=True)
    certificate_id = Column(Integer, ForeignKey("trusted_certificates.id", ondelete="CASCADE"), unique=True, nullable=False)
    certificate_uid = Column(String(100), index=True, nullable=False)
    reason = Column(String(255), nullable=False)
    authority_remarks = Column(Text, nullable=True)
    revoked_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    revoked_at = Column(DateTime, default=_utcnow, nullable=False)

    certificate = relationship("TrustedCertificate", back_populates="revocation")
    revoked_by = relationship("User")


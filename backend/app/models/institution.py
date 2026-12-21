from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship
from app.database import Base

def _utcnow():
    return datetime.now(timezone.utc)

class Institution(Base):
    __tablename__ = "institutions"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(255), index=True, nullable=False)
    website = Column(String(255), nullable=True)
    country = Column(String(100), default="India", nullable=False)
    state = Column(String(100), nullable=True)
    is_verified = Column(Boolean, default=True, nullable=False)
    public_key_pem = Column(Text, nullable=True)
    contact_email = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    certificates = relationship("TrustedCertificate", back_populates="institution")


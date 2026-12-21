import enum
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    VERIFIER = "VERIFIER"
    USER = "USER"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    organization = Column(String(255), nullable=True)
    institution_id = Column(
        Integer, ForeignKey("institutions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    approval_status = Column(String(20), default="APPROVED", nullable=False)
    designation = Column(String(150), nullable=True)
    verification_notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    institution = relationship("Institution")
    uploaded_documents = relationship("UploadedDocument", back_populates="uploader")
    audit_logs = relationship("AuditLog", back_populates="user")

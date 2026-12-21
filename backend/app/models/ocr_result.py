from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import relationship
from app.database import Base

def _utcnow():
    return datetime.now(timezone.utc)

class OcrExtraction(Base):
    __tablename__ = "ocr_extractions"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("uploaded_documents.id", ondelete="CASCADE"), unique=True, nullable=False)
    raw_text = Column(Text, nullable=False)
    
    extracted_student_name = Column(String(255), nullable=True)
    extracted_institution_name = Column(String(255), nullable=True)
    extracted_certificate_id = Column(String(100), index=True, nullable=True)
    extracted_course = Column(String(255), nullable=True)
    extracted_graduation_year = Column(Integer, nullable=True)
    extracted_issue_date = Column(String(50), nullable=True)
    extracted_grade = Column(String(50), nullable=True)
    
    qr_detected = Column(Boolean, default=False, nullable=False)
    qr_payload = Column(Text, nullable=True)
    
    confidence_score = Column(Float, default=0.0, nullable=False)
    processing_time_ms = Column(Integer, default=0, nullable=False)
    engine_used = Column(String(50), default="PyMuPDF+OpenCV", nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    document = relationship("UploadedDocument", back_populates="ocr_result")


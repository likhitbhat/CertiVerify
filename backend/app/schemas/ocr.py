from typing import Optional, Dict, Any
from pydantic import BaseModel

class ExtractedCertificateFields(BaseModel):
    student_name: Optional[str] = None
    institution_name: Optional[str] = None
    certificate_id: Optional[str] = None
    course: Optional[str] = None
    graduation_year: Optional[int] = None
    issue_date: Optional[str] = None
    grade: Optional[str] = None

class OcrResponse(BaseModel):
    document_id: int
    original_filename: str
    file_sha256: str
    raw_text: str
    extracted_fields: ExtractedCertificateFields
    field_confidences: Dict[str, float]
    overall_confidence: float
    qr_detected: bool
    qr_payload: Optional[str] = None
    processing_time_ms: int
    engine_used: str
    anomaly_preview: Optional[Dict[str, Any]] = None


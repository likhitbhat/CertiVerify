from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user_optional
from app.core.rate_limiter import get_client_identifier, rate_limit_dependency
from app.database import get_db
from app.models.document import UploadedDocument
from app.models.ocr_result import OcrExtraction
from app.models.user import User
from app.schemas.ocr import ExtractedCertificateFields, OcrResponse
from app.services.audit_service import AuditService
from app.services.file_validator import (
    FileValidationError,
    calculate_sha256,
    read_upload_bounded,
    sanitize_filename,
    save_validated_upload,
    validate_uploaded_file,
)
from app.services.ocr_engine import OCREngineService

router = APIRouter(prefix="/documents", tags=["Document Upload & OCR"])


@router.post(
    "/upload",
    response_model=OcrResponse,
    dependencies=[Depends(rate_limit_dependency("doc_upload", "UPLOAD_RATE_LIMIT_PER_MINUTE"))],
)
async def upload_document(
    file: UploadFile = File(...),
    request: Request = None,
    current_user: User = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    try:
        file_bytes = await read_upload_bounded(file)
    except FileValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read uploaded file.",
        )

    safe_original_name = sanitize_filename(file.filename)

    # 1. Validation (magic bytes, size, integrity)
    try:
        detected_ext, mime_type, file_size = validate_uploaded_file(
            file_bytes, safe_original_name
        )
    except FileValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # 2. SHA-256 Calculation
    file_sha256 = calculate_sha256(file_bytes)

    # 3. Secure disk storage (path-traversal-safe)
    try:
        unique_filename, storage_path = save_validated_upload(file_bytes, detected_ext)
    except FileValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # 4. Save UploadedDocument record
    user_id = current_user.id if current_user else None
    doc_record = UploadedDocument(
        original_filename=safe_original_name,
        stored_filename=unique_filename,
        file_sha256=file_sha256,
        file_size_bytes=file_size,
        mime_type=mime_type,
        storage_path=str(storage_path),
        uploaded_by_user_id=user_id,
    )
    db.add(doc_record)
    db.flush()

    # 5. Execute OCR & Document Processing
    processing_result = OCREngineService.process_document(file_bytes, detected_ext)
    fields = processing_result["extracted_fields"]

    ocr_record = OcrExtraction(
        document_id=doc_record.id,
        raw_text=processing_result["raw_text"],
        extracted_student_name=fields.get("student_name"),
        extracted_institution_name=fields.get("institution_name"),
        extracted_certificate_id=fields.get("certificate_id"),
        extracted_course=fields.get("course"),
        extracted_graduation_year=fields.get("graduation_year"),
        extracted_issue_date=fields.get("issue_date"),
        extracted_grade=fields.get("grade"),
        qr_detected=processing_result["qr_detected"],
        qr_payload=processing_result["qr_payload"],
        confidence_score=processing_result["overall_confidence"],
        processing_time_ms=processing_result["processing_time_ms"],
        engine_used=processing_result["engine_used"],
    )
    db.add(ocr_record)
    db.commit()
    db.refresh(doc_record)

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="DOCUMENT_UPLOAD",
        details=f"Document uploaded: {safe_original_name} (SHA256: {file_sha256[:16]}...)",
        user_id=user_id,
        target_type="UploadedDocument",
        target_id=str(doc_record.id),
        ip_address=client_ip,
    )

    return OcrResponse(
        document_id=doc_record.id,
        original_filename=doc_record.original_filename,
        file_sha256=doc_record.file_sha256,
        raw_text=ocr_record.raw_text,
        extracted_fields=ExtractedCertificateFields(
            student_name=ocr_record.extracted_student_name,
            institution_name=ocr_record.extracted_institution_name,
            certificate_id=ocr_record.extracted_certificate_id,
            course=ocr_record.extracted_course,
            graduation_year=ocr_record.extracted_graduation_year,
            issue_date=ocr_record.extracted_issue_date,
            grade=ocr_record.extracted_grade,
        ),
        field_confidences=processing_result["field_confidences"],
        overall_confidence=ocr_record.confidence_score,
        qr_detected=ocr_record.qr_detected,
        qr_payload=ocr_record.qr_payload,
        processing_time_ms=ocr_record.processing_time_ms,
        engine_used=ocr_record.engine_used,
        anomaly_preview=processing_result["anomaly_analysis"],
    )

from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.dependencies import get_current_user, get_current_user_optional
from app.core.rate_limiter import get_client_identifier, rate_limit_dependency
from app.database import get_db
from app.models.certificate import TrustedCertificate
from app.models.document import UploadedDocument
from app.models.ocr_result import OcrExtraction
from app.models.user import User, UserRole
from app.models.verification import VerificationResult, VerificationStatus
from app.schemas.ocr import ExtractedCertificateFields
from app.schemas.verification import (
    CheckDetail,
    VerificationFieldMatch,
    VerificationResponse,
)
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
from app.services.verification_engine import VerificationEngine

router = APIRouter(prefix="/verify", tags=["Certificate Verification Engine"])


def build_verification_response(res: VerificationResult) -> VerificationResponse:
    ocr = res.document.ocr_result if res.document else None
    trusted = res.trusted_certificate

    extracted = ExtractedCertificateFields(
        student_name=ocr.extracted_student_name if ocr else None,
        institution_name=ocr.extracted_institution_name if ocr else None,
        certificate_id=ocr.extracted_certificate_id if ocr else None,
        course=ocr.extracted_course if ocr else None,
        graduation_year=ocr.extracted_graduation_year if ocr else None,
        issue_date=ocr.extracted_issue_date if ocr else None,
        grade=ocr.extracted_grade if ocr else None,
    )

    trusted_dict = None
    if trusted:
        trusted_dict = {
            "certificate_id": trusted.certificate_id,
            "student_name": trusted.student_name,
            "institution_name": trusted.institution.name if trusted.institution else None,
            "course_name": trusted.course_name,
            "degree_level": trusted.degree_level,
            "graduation_year": trusted.graduation_year,
            "issue_date": trusted.issue_date,
            "grade_or_marks": trusted.grade_or_marks,
            "file_sha256": trusted.file_sha256,
            "is_active": trusted.is_active,
        }

    checks_out = [
        CheckDetail(
            check_type=c.check_type,
            check_name=c.check_name,
            status=c.status,
            details=c.details,
            score=c.score,
        )
        for c in res.checks
    ]

    matching = [VerificationFieldMatch(**m) for m in (res.matching_fields or [])]
    mismatching = [VerificationFieldMatch(**m) for m in (res.mismatching_fields or [])]

    return VerificationResponse(
        verification_id=res.verification_id,
        document_id=res.document_id,
        final_status=res.final_status,
        confidence_score=res.confidence_score,
        verification_timestamp=res.created_at,
        extracted_fields=extracted,
        trusted_fields=trusted_dict,
        matching_fields=matching,
        mismatching_fields=mismatching,
        individual_checks=checks_out,
        anomaly_analysis=res.anomaly_details or {},
        summary=res.summary,
        recommendation=res.recommendation,
        missing_evidence=res.missing_evidence,
    )


def _check_verification_access(res: VerificationResult, current_user: Optional[User]) -> None:
    """Enforces ownership/RBAC on user-owned verification records to prevent IDOR."""
    if res.verified_by_user_id is None:
        return
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to view this verification record.",
        )
    if current_user.role in (UserRole.ADMIN, UserRole.VERIFIER):
        return
    if current_user.id != res.verified_by_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this verification record.",
        )


@router.post("/document/{document_id}", response_model=VerificationResponse)
def verify_document_by_id(
    document_id: int,
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    document = db.query(UploadedDocument).filter(UploadedDocument.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Uploaded document not found.")

    if document.uploaded_by_user_id is not None:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required to verify this document.",
            )
        if (
            current_user.id != document.uploaded_by_user_id
            and current_user.role not in (UserRole.ADMIN, UserRole.VERIFIER)
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to verify another user's document.",
            )

    ocr_record = db.query(OcrExtraction).filter(OcrExtraction.document_id == document_id).first()
    if not ocr_record:
        raise HTTPException(
            status_code=400, detail="OCR processing has not been performed on this document."
        )

    # Re-run anomaly detector on image if needed
    anomaly_data = {}
    try:
        with open(document.storage_path, "rb") as f:
            file_bytes = f.read()
        proc = OCREngineService.process_document(
            file_bytes, document.mime_type.split("/")[-1]
        )
        anomaly_data = proc.get("anomaly_analysis", {})
    except Exception:
        pass

    user_id = current_user.id if current_user else document.uploaded_by_user_id
    result = VerificationEngine.verify(
        db, document, ocr_record, anomaly_data, user_id=user_id
    )

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="CERTIFICATE_VERIFIED",
        details=f"Verification completed for document {document_id}: Status {result.final_status.value} (ID: {result.verification_id})",
        user_id=user_id,
        target_type="VerificationResult",
        target_id=result.verification_id,
        ip_address=client_ip,
    )

    return build_verification_response(result)


@router.post(
    "/direct",
    response_model=VerificationResponse,
    dependencies=[Depends(rate_limit_dependency("verify_direct", "UPLOAD_RATE_LIMIT_PER_MINUTE"))],
)
async def verify_direct_upload(
    file: UploadFile = File(...),
    request: Request = None,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """Convenient end-to-end endpoint: upload + OCR + verification engine."""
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

    try:
        detected_ext, mime_type, file_size = validate_uploaded_file(
            file_bytes, safe_original_name
        )
    except FileValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    file_sha256 = calculate_sha256(file_bytes)

    try:
        unique_filename, storage_path = save_validated_upload(file_bytes, detected_ext)
    except FileValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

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

    # Verification Engine
    result = VerificationEngine.verify(
        db, doc_record, ocr_record, processing_result["anomaly_analysis"], user_id=user_id
    )

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="DIRECT_VERIFY",
        details=f"Direct verification of {safe_original_name} -> Status: {result.final_status.value}",
        user_id=user_id,
        target_type="VerificationResult",
        target_id=result.verification_id,
        ip_address=client_ip,
    )

    return build_verification_response(result)


@router.get("/result/{verification_id}", response_model=VerificationResponse)
def get_verification_by_id(
    verification_id: str,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    res = (
        db.query(VerificationResult)
        .options(
            joinedload(VerificationResult.document).joinedload(UploadedDocument.ocr_result),
            joinedload(VerificationResult.trusted_certificate).joinedload(
                TrustedCertificate.institution
            ),
            selectinload(VerificationResult.checks),
        )
        .filter(VerificationResult.verification_id == verification_id)
        .first()
    )
    if not res:
        raise HTTPException(status_code=404, detail="Verification result record not found.")

    _check_verification_access(res, current_user)
    return build_verification_response(res)


@router.get("/history", response_model=List[VerificationResponse])
def get_verification_history(
    status_filter: Optional[VerificationStatus] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(VerificationResult).options(
        joinedload(VerificationResult.document).joinedload(UploadedDocument.ocr_result),
        joinedload(VerificationResult.trusted_certificate).joinedload(
            TrustedCertificate.institution
        ),
        selectinload(VerificationResult.checks),
    )

    # Regular users only see their own verifications; VERIFIER/ADMIN see consortium history
    if current_user.role == UserRole.USER:
        query = query.filter(VerificationResult.verified_by_user_id == current_user.id)

    if status_filter:
        query = query.filter(VerificationResult.final_status == status_filter)

    if search:
        query = (
            query.join(UploadedDocument)
            .outerjoin(OcrExtraction, UploadedDocument.id == OcrExtraction.document_id)
            .filter(
                (VerificationResult.verification_id.ilike(f"%{search}%"))
                | (UploadedDocument.original_filename.ilike(f"%{search}%"))
                | (OcrExtraction.extracted_student_name.ilike(f"%{search}%"))
                | (OcrExtraction.extracted_certificate_id.ilike(f"%{search}%"))
            )
        )

    results = (
        query.order_by(desc(VerificationResult.created_at))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [build_verification_response(r) for r in results]

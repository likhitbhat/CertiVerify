from typing import List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user_optional
from app.database import get_db
from app.models.certificate import TrustedCertificate
from app.models.document import UploadedDocument
from app.models.institution import Institution
from app.models.revocation import CertificateRevocation
from app.models.user import User, UserRole
from app.models.verification import VerificationResult, VerificationStatus
from app.schemas.audit import DashboardStatsResponse, VerificationStatusCount

router = APIRouter(prefix="/stats", tags=["Dashboard Analytics & Metrics"])


@router.get("/dashboard", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    # Role-based verification query scoping
    ver_count_query = db.query(
        VerificationResult.final_status, func.count(VerificationResult.id)
    )
    if current_user is not None and current_user.role in (
        UserRole.USER,
        UserRole.VERIFIER,
    ):
        ver_count_query = ver_count_query.filter(
            VerificationResult.verified_by_user_id == current_user.id
        )

    rows = ver_count_query.group_by(VerificationResult.final_status).all()
    counts = {status_val: cnt for status_val, cnt in rows}

    verified_count = counts.get(VerificationStatus.VERIFIED, 0)
    suspicious_count = counts.get(VerificationStatus.SUSPICIOUS, 0)
    unverified_count = counts.get(VerificationStatus.UNVERIFIED, 0)
    invalid_count = counts.get(VerificationStatus.INVALID, 0)
    total_verifications = (
        verified_count + suspicious_count + unverified_count + invalid_count
    )

    status_distribution = [
        VerificationStatusCount(status=VerificationStatus.VERIFIED, count=verified_count),
        VerificationStatusCount(status=VerificationStatus.SUSPICIOUS, count=suspicious_count),
        VerificationStatusCount(status=VerificationStatus.UNVERIFIED, count=unverified_count),
        VerificationStatusCount(status=VerificationStatus.INVALID, count=invalid_count),
    ]

    total_trusted = 0
    total_inst = 0
    total_rev = 0
    issued_certificates_count = 0
    verified_by_me_count = 0
    pending_verifiers_count = 0
    verified_certificate_numbers: List[str] = []

    if current_user is None or current_user.role == UserRole.ADMIN:
        total_trusted = db.query(func.count(TrustedCertificate.id)).scalar() or 0
        total_inst = db.query(func.count(Institution.id)).scalar() or 0
        total_rev = db.query(func.count(CertificateRevocation.id)).scalar() or 0
        issued_certificates_count = total_trusted
        if current_user is not None and current_user.role == UserRole.ADMIN:
            pending_verifiers_count = (
                db.query(func.count(User.id))
                .filter(User.role == UserRole.VERIFIER, User.approval_status == "PENDING")
                .scalar()
                or 0
            )
    elif current_user.role == UserRole.VERIFIER:
        verified_by_me_count = total_verifications
        cert_scope = db.query(TrustedCertificate.id)
        if current_user.institution_id is not None:
            cert_scope = cert_scope.filter(
                or_(
                    TrustedCertificate.institution_id == current_user.institution_id,
                    TrustedCertificate.issued_by_user_id == current_user.id,
                )
            )
            total_inst = 1
        else:
            cert_scope = cert_scope.filter(
                TrustedCertificate.issued_by_user_id == current_user.id
            )
        scoped_cert_ids = [row[0] for row in cert_scope.all()]
        issued_certificates_count = len(scoped_cert_ids)
        total_trusted = issued_certificates_count
        if scoped_cert_ids:
            total_rev = (
                db.query(func.count(CertificateRevocation.id))
                .filter(CertificateRevocation.certificate_id.in_(scoped_cert_ids))
                .scalar()
                or 0
            )
    elif current_user.role == UserRole.USER:
        verified_by_me_count = total_verifications
        verified_rows = (
            db.query(VerificationResult)
            .options(
                joinedload(VerificationResult.document).joinedload(UploadedDocument.ocr_result),
                joinedload(VerificationResult.trusted_certificate),
            )
            .filter(
                VerificationResult.verified_by_user_id == current_user.id,
                VerificationResult.final_status == VerificationStatus.VERIFIED,
            )
            .order_by(desc(VerificationResult.created_at))
            .all()
        )
        seen_ids = set()
        for r in verified_rows:
            cid = None
            if r.trusted_certificate and r.trusted_certificate.certificate_id:
                cid = r.trusted_certificate.certificate_id
            elif r.document and r.document.ocr_result:
                cid = r.document.ocr_result.extracted_certificate_id
            if cid and cid not in seen_ids:
                seen_ids.add(cid)
                verified_certificate_numbers.append(cid)

    recent_list = []
    if current_user is not None:
        recent_query = db.query(VerificationResult).options(
            joinedload(VerificationResult.document).joinedload(UploadedDocument.ocr_result),
            joinedload(VerificationResult.trusted_certificate),
        )
        if current_user.role in (UserRole.USER, UserRole.VERIFIER):
            recent_query = recent_query.filter(
                VerificationResult.verified_by_user_id == current_user.id
            )
        recent_results = (
            recent_query.order_by(desc(VerificationResult.created_at)).limit(8).all()
        )
        for r in recent_results:
            ocr = r.document.ocr_result if r.document else None
            recent_list.append(
                {
                    "verification_id": r.verification_id,
                    "filename": r.document.original_filename if r.document else "document",
                    "student_name": ocr.extracted_student_name
                    if ocr
                    else (
                        r.trusted_certificate.student_name
                        if r.trusted_certificate
                        else "Unknown"
                    ),
                    "certificate_id": ocr.extracted_certificate_id
                    if ocr
                    else (
                        r.trusted_certificate.certificate_id
                        if r.trusted_certificate
                        else "N/A"
                    ),
                    "status": r.final_status.value,
                    "confidence": r.confidence_score,
                    "created_at": r.created_at.isoformat(),
                }
            )

    return DashboardStatsResponse(
        viewer_role=current_user.role.value if current_user else None,
        total_verifications=total_verifications,
        verified_count=verified_count,
        suspicious_count=suspicious_count,
        unverified_count=unverified_count,
        invalid_count=invalid_count,
        total_trusted_certificates=total_trusted,
        total_institutions=total_inst,
        total_revocations=total_rev,
        issued_certificates_count=issued_certificates_count,
        verified_by_me_count=verified_by_me_count,
        pending_verifiers_count=pending_verifiers_count,
        verified_certificate_numbers=verified_certificate_numbers,
        recent_verifications=recent_list,
        status_distribution=status_distribution,
    )

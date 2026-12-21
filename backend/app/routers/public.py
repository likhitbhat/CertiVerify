from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.rate_limiter import get_client_identifier, rate_limit_dependency
from app.database import get_db
from app.models.certificate import TrustedCertificate
from app.models.revocation import CertificateRevocation
from app.models.verification import VerificationStatus
from app.schemas.verification import PublicLookupResponse
from app.services.audit_service import AuditService
from app.services.hmac_service import verify_certificate_hmac

router = APIRouter(prefix="/public", tags=["Public Verification Portal"])


@router.get(
    "/lookup",
    response_model=PublicLookupResponse,
    dependencies=[Depends(rate_limit_dependency("public_lookup", "PUBLIC_RATE_LIMIT_PER_MINUTE"))],
)
def public_certificate_lookup(
    request: Request,
    certificate_id: str = Query(
        ...,
        min_length=2,
        max_length=100,
        description="Official Certificate ID or Registration Number",
    ),
    sig: Optional[str] = Query(
        None,
        max_length=128,
        description="Optional HMAC-SHA256 signature from verification QR URL",
    ),
    db: Session = Depends(get_db),
):
    clean_id = certificate_id.strip()
    clean_sig = sig.strip() if sig and sig.strip() else None
    client_ip = get_client_identifier(request)

    cert = (
        db.query(TrustedCertificate)
        .options(
            joinedload(TrustedCertificate.institution),
            joinedload(TrustedCertificate.revocation),
        )
        .filter(TrustedCertificate.certificate_id.ilike(clean_id))
        .first()
    )

    if not cert:
        revocation = (
            db.query(CertificateRevocation)
            .filter(CertificateRevocation.certificate_uid.ilike(clean_id))
            .first()
        )
        if revocation:
            sig_status = "INVALID" if clean_sig else "NOT_PROVIDED"
            sig_valid = False if clean_sig else None
            AuditService.log_event(
                db,
                action="PUBLIC_VERIFY_LOOKUP",
                target_type="TrustedCertificate",
                target_id=clean_id,
                details=f"Public lookup for {clean_id} -> status=INVALID (revoked), sig={sig_status}",
                ip_address=client_ip,
            )
            return PublicLookupResponse(
                certificate_id=clean_id,
                student_name="Confidential / Revoked Record",
                institution_name="Authoritative Registry",
                course_name="N/A",
                degree_level="N/A",
                graduation_year=0,
                issue_date="N/A",
                is_active=False,
                is_revoked=True,
                revocation_reason=revocation.reason,
                signature_valid=sig_valid,
                signature_status=sig_status,
                verification_status=VerificationStatus.INVALID,
                status_summary=f"This credential has been officially marked INVALID / REVOKED. Reason: {revocation.reason}",
            )

        AuditService.log_event(
            db,
            action="PUBLIC_VERIFY_LOOKUP",
            target_type="TrustedCertificate",
            target_id=clean_id,
            details=f"Public lookup for {clean_id} -> status=UNVERIFIED (not found), sig={'PROVIDED' if clean_sig else 'NOT_PROVIDED'}",
            ip_address=client_ip,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Certificate ID '{clean_id}' is not registered in the public consortium directory. Note: an unlisted certificate is UNVERIFIED and does not automatically mean forged.",
        )

    is_revoked = cert.revocation is not None
    rev_reason = cert.revocation.reason if is_revoked else None
    inst_name = cert.institution.name if cert.institution else "Accredited University"

    signature_valid: Optional[bool] = None
    signature_status = "NOT_PROVIDED"
    if clean_sig is not None:
        signature_valid = verify_certificate_hmac(cert, clean_sig)
        signature_status = "VALID" if signature_valid else "INVALID"

    if is_revoked:
        ver_status = VerificationStatus.INVALID
        summary = f"Credential is confirmed REVOKED by {inst_name}. Reason: {rev_reason}."
    elif signature_valid is False:
        ver_status = VerificationStatus.SUSPICIOUS
        summary = (
            f"HMAC-SHA256 cryptographic signature check FAILED for {cert.certificate_id}. "
            "The QR signature or credential link may have been forged or altered."
        )
    elif not cert.is_active:
        ver_status = VerificationStatus.SUSPICIOUS
        summary = "Credential record is currently suspended or inactive pending administrative review."
    else:
        ver_status = VerificationStatus.VERIFIED
        summary = f"Official active credential record confirmed by {inst_name}."

    AuditService.log_event(
        db,
        action="PUBLIC_VERIFY_LOOKUP",
        target_type="TrustedCertificate",
        target_id=cert.certificate_id,
        details=f"Public lookup for {cert.certificate_id} -> status={ver_status.value}, sig={signature_status}",
        ip_address=client_ip,
    )

    return PublicLookupResponse(
        certificate_id=cert.certificate_id,
        student_name=cert.student_name,
        institution_name=inst_name,
        course_name=cert.course_name,
        degree_level=cert.degree_level,
        graduation_year=cert.graduation_year,
        issue_date=cert.issue_date,
        is_active=cert.is_active,
        is_revoked=is_revoked,
        revocation_reason=rev_reason,
        signature_valid=signature_valid,
        signature_status=signature_status,
        verification_status=ver_status,
        status_summary=summary,
    )

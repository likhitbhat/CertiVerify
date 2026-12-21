from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin, require_verifier_or_admin
from app.core.rate_limiter import get_client_identifier
from app.database import get_db
from app.models.certificate import TrustedCertificate
from app.models.revocation import CertificateRevocation
from app.models.user import User, UserRole
from app.schemas.revocation import RevocationCreate, RevocationResponse
from app.services.audit_service import AuditService

router = APIRouter(prefix="/revocations", tags=["Certificate Revocation Registry"])


@router.get("", response_model=List[RevocationResponse])
def list_revocations(
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    return (
        db.query(CertificateRevocation)
        .order_by(desc(CertificateRevocation.revoked_at))
        .offset(offset)
        .limit(min(limit, 200))
        .all()
    )


@router.post("", response_model=RevocationResponse, status_code=status.HTTP_201_CREATED)
def revoke_certificate(
    rev_in: RevocationCreate,
    request: Request,
    current_user: User = Depends(require_verifier_or_admin),
    db: Session = Depends(get_db),
):
    clean_uid = rev_in.certificate_uid.strip()

    cert = (
        db.query(TrustedCertificate)
        .filter(TrustedCertificate.certificate_id.ilike(clean_uid))
        .first()
    )
    if not cert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cannot revoke: Certificate ID '{clean_uid}' not found in trusted registry.",
        )

    if current_user.role == UserRole.VERIFIER:
        owns_by_user = cert.issued_by_user_id == current_user.id
        owns_by_inst = (
            current_user.institution_id is not None
            and cert.institution_id == current_user.institution_id
        )
        if not (owns_by_user or owns_by_inst):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Verifiers can only revoke certificates issued by their institution.",
            )

    existing_rev = (
        db.query(CertificateRevocation)
        .filter(CertificateRevocation.certificate_uid.ilike(clean_uid))
        .first()
    )
    if existing_rev:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Certificate '{clean_uid}' is already revoked on {existing_rev.revoked_at.strftime('%Y-%m-%d')}.",
        )

    rev = CertificateRevocation(
        certificate_id=cert.id,
        certificate_uid=cert.certificate_id,
        reason=rev_in.reason.strip(),
        authority_remarks=rev_in.authority_remarks.strip()
        if rev_in.authority_remarks
        else None,
        revoked_by_user_id=current_user.id,
        revoked_at=datetime.now(timezone.utc),
    )
    cert.is_active = False

    db.add(rev)
    db.commit()
    db.refresh(rev)

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="CERTIFICATE_REVOKED",
        details=f"Certificate {clean_uid} was REVOKED for reason: {rev.reason}",
        user_id=current_user.id,
        target_type="CertificateRevocation",
        target_id=str(rev.id),
        ip_address=client_ip,
    )

    return rev


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_revocation(
    id: int,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rev = db.query(CertificateRevocation).filter(CertificateRevocation.id == id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Revocation record not found.")

    cert = (
        db.query(TrustedCertificate)
        .filter(TrustedCertificate.id == rev.certificate_id)
        .first()
    )
    if cert:
        cert.is_active = True

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="REVOCATION_CANCELLED",
        details=f"Revocation cancelled for certificate {rev.certificate_uid}. Reinstated to active.",
        user_id=current_user.id,
        target_type="CertificateRevocation",
        target_id=str(rev.id),
        ip_address=client_ip,
    )

    db.delete(rev)
    db.commit()
    return None

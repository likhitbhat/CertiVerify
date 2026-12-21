import csv
import io
import uuid
from typing import List, Optional
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import require_admin, require_verifier_or_admin
from app.core.rate_limiter import get_client_identifier
from app.database import get_db
from app.models.certificate import TrustedCertificate
from app.models.institution import Institution
from app.models.user import User, UserRole
from app.schemas.certificate import (
    CSVImportSummary,
    TrustedCertificateCreate,
    TrustedCertificateResponse,
    TrustedCertificateUpdate,
)
from app.services.audit_service import AuditService
from app.services.certificate_generator import CertificatePDFGenerator
from app.services.file_validator import (
    FileValidationError,
    calculate_sha256,
    read_upload_bounded,
    sanitize_filename,
)
from app.services.hmac_service import (
    build_verification_qr_url,
    compute_certificate_hmac,
    compute_certificate_hmac_for_record,
    generate_qr_png_bytes,
)

router = APIRouter(prefix="/certificates", tags=["Trusted Certificate Registry Management"])

MAX_CSV_ROWS = 5000


def _generate_unique_certificate_id(db: Session, graduation_year: int) -> str:
    for _ in range(10):
        candidate = f"CERT-{graduation_year}-{uuid.uuid4().hex[:8].upper()}"
        exists = (
            db.query(TrustedCertificate.id)
            .filter(TrustedCertificate.certificate_id.ilike(candidate))
            .first()
        )
        if not exists:
            return candidate
    return f"CERT-{graduation_year}-{uuid.uuid4().hex[:12].upper()}"


def _apply_verifier_scope(query, current_user: User):
    if current_user.role == UserRole.ADMIN:
        return query
    if current_user.institution_id is not None:
        return query.filter(
            or_(
                TrustedCertificate.institution_id == current_user.institution_id,
                TrustedCertificate.issued_by_user_id == current_user.id,
            )
        )
    return query.filter(TrustedCertificate.issued_by_user_id == current_user.id)


def _assert_verifier_cert_access(cert: TrustedCertificate, current_user: User) -> None:
    if current_user.role == UserRole.ADMIN:
        return
    owns_by_user = cert.issued_by_user_id == current_user.id
    owns_by_inst = (
        current_user.institution_id is not None
        and cert.institution_id == current_user.institution_id
    )
    if not (owns_by_user or owns_by_inst):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verifiers can only access or manage certificates issued by their institution.",
        )


@router.get("", response_model=List[TrustedCertificateResponse])
def list_certificates(
    institution_id: Optional[int] = Query(None),
    year: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_verifier_or_admin),
    db: Session = Depends(get_db),
):
    query = db.query(TrustedCertificate).options(
        joinedload(TrustedCertificate.institution),
        joinedload(TrustedCertificate.revocation),
    )
    query = _apply_verifier_scope(query, current_user)

    if institution_id:
        query = query.filter(TrustedCertificate.institution_id == institution_id)
    if year:
        query = query.filter(TrustedCertificate.graduation_year == year)
    if search:
        query = query.filter(
            (TrustedCertificate.certificate_id.ilike(f"%{search}%"))
            | (TrustedCertificate.student_name.ilike(f"%{search}%"))
            | (TrustedCertificate.course_name.ilike(f"%{search}%"))
        )

    return (
        query.order_by(desc(TrustedCertificate.created_at))
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.post("", response_model=TrustedCertificateResponse, status_code=status.HTTP_201_CREATED)
def create_certificate(
    cert_in: TrustedCertificateCreate,
    request: Request,
    current_user: User = Depends(require_verifier_or_admin),
    db: Session = Depends(get_db),
):
    target_institution_id = cert_in.institution_id
    if current_user.role == UserRole.VERIFIER:
        if not current_user.institution_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your verifier account is not assigned to an accredited institution.",
            )
        if cert_in.institution_id and cert_in.institution_id != current_user.institution_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Verifiers can only issue certificates for their own institution.",
            )
        target_institution_id = current_user.institution_id

    if cert_in.certificate_id:
        cert_uid = cert_in.certificate_id.strip()
        existing = (
            db.query(TrustedCertificate)
            .filter(TrustedCertificate.certificate_id.ilike(cert_uid))
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Certificate ID '{cert_uid}' already exists in registry.",
            )
    else:
        cert_uid = _generate_unique_certificate_id(db, cert_in.graduation_year)

    inst = db.query(Institution).filter(Institution.id == target_institution_id).first()
    if not inst:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Institution with ID {target_institution_id} does not exist.",
        )

    student_name = cert_in.student_name.strip()
    course_name = cert_in.course_name.strip()
    degree_level = cert_in.degree_level.strip()
    issue_date = cert_in.issue_date.strip()

    hmac_sig = compute_certificate_hmac(
        certificate_id=cert_uid,
        student_name=student_name,
        institution_id=target_institution_id,
        course_name=course_name,
        degree_level=degree_level,
        graduation_year=cert_in.graduation_year,
        issue_date=issue_date,
    )
    qr_payload = cert_in.qr_payload or build_verification_qr_url(cert_uid, hmac_sig)

    cert = TrustedCertificate(
        certificate_id=cert_uid,
        student_name=student_name,
        student_email=cert_in.student_email.strip() if cert_in.student_email else None,
        institution_id=target_institution_id,
        course_name=course_name,
        degree_level=degree_level,
        graduation_year=cert_in.graduation_year,
        issue_date=issue_date,
        grade_or_marks=cert_in.grade_or_marks.strip() if cert_in.grade_or_marks else None,
        file_sha256=cert_in.file_sha256.strip().lower() if cert_in.file_sha256 else None,
        hmac_signature=hmac_sig,
        qr_payload=qr_payload,
        issued_by_user_id=current_user.id,
        is_active=cert_in.is_active,
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="TRUSTED_CERT_CREATED",
        details=f"Trusted certificate created: {cert.certificate_id} for {cert.student_name}",
        user_id=current_user.id,
        target_type="TrustedCertificate",
        target_id=str(cert.id),
        ip_address=client_ip,
    )

    return cert


@router.get("/{id}", response_model=TrustedCertificateResponse)
def get_certificate(
    id: int,
    current_user: User = Depends(require_verifier_or_admin),
    db: Session = Depends(get_db),
):
    cert = (
        db.query(TrustedCertificate)
        .options(
            joinedload(TrustedCertificate.institution),
            joinedload(TrustedCertificate.revocation),
        )
        .filter(TrustedCertificate.id == id)
        .first()
    )
    if not cert:
        raise HTTPException(status_code=404, detail="Trusted certificate not found.")
    _assert_verifier_cert_access(cert, current_user)
    return cert


@router.get("/{id}/qr")
def get_certificate_qr(
    id: int,
    current_user: User = Depends(require_verifier_or_admin),
    db: Session = Depends(get_db),
):
    cert = db.query(TrustedCertificate).filter(TrustedCertificate.id == id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Trusted certificate not found.")
    _assert_verifier_cert_access(cert, current_user)

    hmac_sig = cert.hmac_signature or compute_certificate_hmac_for_record(cert)
    if not cert.hmac_signature:
        cert.hmac_signature = hmac_sig
    qr_url = (
        cert.qr_payload
        if cert.qr_payload and "sig=" in cert.qr_payload
        else build_verification_qr_url(cert.certificate_id, hmac_sig)
    )
    if not cert.qr_payload:
        cert.qr_payload = qr_url
    db.commit()

    png_bytes = generate_qr_png_bytes(qr_url)
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={
            "Content-Disposition": f'inline; filename="QR_{cert.certificate_id}.png"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/{id}/pdf")
def download_issued_certificate_pdf(
    id: int,
    request: Request,
    current_user: User = Depends(require_verifier_or_admin),
    db: Session = Depends(get_db),
):
    cert = (
        db.query(TrustedCertificate)
        .options(joinedload(TrustedCertificate.institution))
        .filter(TrustedCertificate.id == id)
        .first()
    )
    if not cert:
        raise HTTPException(status_code=404, detail="Trusted certificate not found.")
    _assert_verifier_cert_access(cert, current_user)

    if not cert.hmac_signature:
        cert.hmac_signature = compute_certificate_hmac_for_record(cert)
    if not cert.qr_payload or "sig=" not in cert.qr_payload:
        cert.qr_payload = build_verification_qr_url(
            cert.certificate_id, cert.hmac_signature
        )

    pdf_bytes = CertificatePDFGenerator.generate_pdf(cert)
    pdf_sha256 = calculate_sha256(pdf_bytes)
    if not cert.file_sha256:
        cert.file_sha256 = pdf_sha256
    db.commit()

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="CERTIFICATE_PDF_ISSUED",
        details=f"Official PDF issued for certificate {cert.certificate_id}",
        user_id=current_user.id,
        target_type="TrustedCertificate",
        target_id=str(cert.id),
        ip_address=client_ip,
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="Certificate_{cert.certificate_id}.pdf"',
            "Cache-Control": "no-store",
        },
    )


@router.put("/{id}", response_model=TrustedCertificateResponse)
def update_certificate(
    id: int,
    cert_in: TrustedCertificateUpdate,
    request: Request,
    current_user: User = Depends(require_verifier_or_admin),
    db: Session = Depends(get_db),
):
    cert = db.query(TrustedCertificate).filter(TrustedCertificate.id == id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Trusted certificate not found.")
    _assert_verifier_cert_access(cert, current_user)

    updates = cert_in.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(cert, field, value)

    cert.hmac_signature = compute_certificate_hmac_for_record(cert)
    if "qr_payload" not in updates and (
        not cert.qr_payload or "/public-verify?cert_id=" in cert.qr_payload
    ):
        cert.qr_payload = build_verification_qr_url(
            cert.certificate_id, cert.hmac_signature
        )

    db.commit()
    db.refresh(cert)

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="TRUSTED_CERT_UPDATED",
        details=f"Certificate {cert.certificate_id} updated.",
        user_id=current_user.id,
        target_type="TrustedCertificate",
        target_id=str(cert.id),
        ip_address=client_ip,
    )

    return cert


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_certificate(
    id: int,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cert = db.query(TrustedCertificate).filter(TrustedCertificate.id == id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Trusted certificate not found.")

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="TRUSTED_CERT_DELETED",
        details=f"Certificate {cert.certificate_id} deleted from registry.",
        user_id=current_user.id,
        target_type="TrustedCertificate",
        target_id=str(cert.id),
        ip_address=client_ip,
    )

    db.delete(cert)
    db.commit()
    return None


@router.post("/import-csv", response_model=CSVImportSummary)
async def import_certificates_csv(
    file: UploadFile = File(...),
    request: Request = None,
    current_user: User = Depends(require_verifier_or_admin),
    db: Session = Depends(get_db),
):
    if current_user.role == UserRole.VERIFIER and not current_user.institution_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your verifier account is not assigned to an accredited institution.",
        )

    safe_name = sanitize_filename(file.filename)
    if not safe_name.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400, detail="Only .csv files are supported for bulk import."
        )

    try:
        content = await read_upload_bounded(file, max_size_mb=5)
    except FileValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            decoded = content.decode("latin-1")
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to decode CSV file encoding.")

    reader = csv.DictReader(io.StringIO(decoded))
    required_cols = {
        "certificate_id",
        "student_name",
        "institution_code",
        "course_name",
        "graduation_year",
    }
    clean_fieldnames = {col.strip() for col in (reader.fieldnames or []) if col}
    if not required_cols.issubset(clean_fieldnames):
        raise HTTPException(
            status_code=400,
            detail=f"CSV missing mandatory columns: {required_cols - clean_fieldnames}. Expected: {list(required_cols)}",
        )

    total_rows = 0
    imported = 0
    skipped_duplicates = 0
    errors: List[str] = []

    institutions = {inst.code.upper(): inst.id for inst in db.query(Institution).all()}
    verifier_inst_code = None
    if current_user.role == UserRole.VERIFIER:
        v_inst = (
            db.query(Institution)
            .filter(Institution.id == current_user.institution_id)
            .first()
        )
        verifier_inst_code = v_inst.code.upper() if v_inst else None

    existing_ids = {
        row[0].lower()
        for row in db.query(TrustedCertificate.certificate_id).all()
        if row[0]
    }

    for row_idx, row in enumerate(reader, start=2):
        if total_rows >= MAX_CSV_ROWS:
            errors.append(f"Row limit ({MAX_CSV_ROWS}) exceeded; remaining rows skipped.")
            break
        total_rows += 1
        cid = (row.get("certificate_id") or "").strip()
        sname = (row.get("student_name") or "").strip()
        icode = (row.get("institution_code") or "").strip().upper()
        course = (row.get("course_name") or "").strip()
        year_str = (row.get("graduation_year") or "").strip()

        if not cid or not sname or not icode:
            errors.append(
                f"Row {row_idx}: Missing required fields (id, student name, or institution code)."
            )
            continue

        if icode not in institutions:
            errors.append(
                f"Row {row_idx}: Unknown institution code '{icode}'. Please register institution first."
            )
            continue

        if current_user.role == UserRole.VERIFIER and icode != verifier_inst_code:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Row {row_idx}: Verifiers can only import certificates for their assigned institution ({verifier_inst_code}).",
            )

        try:
            year = int(year_str)
            if year < 1900 or year > 2100:
                raise ValueError("Out of range")
        except ValueError:
            errors.append(f"Row {row_idx}: Invalid graduation year '{year_str}'.")
            continue

        if cid.lower() in existing_ids:
            skipped_duplicates += 1
            continue

        existing_ids.add(cid.lower())
        inst_id = institutions[icode]
        course_val = course or "Bachelor of Technology"
        degree_val = (row.get("degree_level") or "Undergraduate").strip()
        issue_val = (row.get("issue_date") or "").strip() or f"{year}-06-15"

        hmac_sig = compute_certificate_hmac(
            certificate_id=cid,
            student_name=sname,
            institution_id=inst_id,
            course_name=course_val,
            degree_level=degree_val,
            graduation_year=year,
            issue_date=issue_val,
        )
        qr_val = build_verification_qr_url(cid, hmac_sig)

        new_cert = TrustedCertificate(
            certificate_id=cid,
            student_name=sname,
            student_email=(row.get("student_email") or "").strip() or None,
            institution_id=inst_id,
            course_name=course_val,
            degree_level=degree_val,
            graduation_year=year,
            issue_date=issue_val,
            grade_or_marks=(row.get("grade_or_marks") or "").strip() or None,
            file_sha256=(row.get("file_sha256") or "").strip().lower() or None,
            hmac_signature=hmac_sig,
            qr_payload=qr_val,
            issued_by_user_id=current_user.id,
            is_active=True,
        )
        db.add(new_cert)
        imported += 1

    db.commit()

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="CSV_BULK_IMPORT",
        details=f"CSV import processed: {imported} imported, {skipped_duplicates} duplicates skipped, {len(errors)} errors.",
        user_id=current_user.id,
        target_type="TrustedCertificate",
        ip_address=client_ip,
    )

    return CSVImportSummary(
        total_rows=total_rows,
        imported_count=imported,
        skipped_duplicates=skipped_duplicates,
        errors=errors[:20],
    )

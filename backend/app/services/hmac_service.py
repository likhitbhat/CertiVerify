import hashlib
import hmac
import io
import json
from typing import Optional
from urllib.parse import quote_plus
import qrcode

from app.config import settings
from app.models.certificate import TrustedCertificate


def build_canonical_certificate_payload(
    certificate_id: str,
    student_name: str,
    institution_id: int,
    course_name: str,
    degree_level: str,
    graduation_year: int,
    issue_date: str,
) -> str:
    payload = {
        "certificate_id": certificate_id.strip().upper(),
        "student_name": student_name.strip(),
        "institution_id": int(institution_id),
        "course_name": course_name.strip(),
        "degree_level": degree_level.strip(),
        "graduation_year": int(graduation_year),
        "issue_date": issue_date.strip(),
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def compute_certificate_hmac(
    certificate_id: str,
    student_name: str,
    institution_id: int,
    course_name: str,
    degree_level: str,
    graduation_year: int,
    issue_date: str,
) -> str:
    canonical = build_canonical_certificate_payload(
        certificate_id=certificate_id,
        student_name=student_name,
        institution_id=institution_id,
        course_name=course_name,
        degree_level=degree_level,
        graduation_year=graduation_year,
        issue_date=issue_date,
    )
    key = settings.hmac_signing_key.encode("utf-8")
    return hmac.new(key, canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def compute_certificate_hmac_for_record(cert: TrustedCertificate) -> str:
    return compute_certificate_hmac(
        certificate_id=cert.certificate_id,
        student_name=cert.student_name,
        institution_id=cert.institution_id,
        course_name=cert.course_name,
        degree_level=cert.degree_level,
        graduation_year=cert.graduation_year,
        issue_date=cert.issue_date,
    )


def verify_certificate_hmac(
    cert: TrustedCertificate, provided_signature: Optional[str]
) -> bool:
    if not provided_signature:
        return False
    expected = cert.hmac_signature or compute_certificate_hmac_for_record(cert)
    return hmac.compare_digest(expected.lower(), provided_signature.strip().lower())


def build_verification_qr_url(certificate_id: str, hmac_signature: str) -> str:
    base = settings.FRONTEND_BASE_URL.rstrip("/")
    return f"{base}/public-verify?cert_id={quote_plus(certificate_id.strip())}&sig={hmac_signature}"


def generate_qr_png_bytes(payload: str) -> bytes:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

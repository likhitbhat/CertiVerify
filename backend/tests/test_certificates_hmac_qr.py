import cv2
import numpy as np
from app.services.certificate_generator import CertificatePDFGenerator
from app.models.certificate import TrustedCertificate
from app.services.qr_service import QRVerificationService


def test_auto_generated_unique_certificate_id_and_hmac(client, admin_headers, seed_test_data):
    inst_id = seed_test_data["institution_id"]
    payload = {
        "student_name": "Elena Rostova",
        "student_email": "elena@mit.edu",
        "institution_id": inst_id,
        "course_name": "Bachelor of Technology in Computer Science",
        "degree_level": "Undergraduate",
        "graduation_year": 2025,
        "issue_date": "2025-06-15",
        "grade_or_marks": "First Class with Distinction",
    }
    res1 = client.post("/api/v1/certificates", json=payload, headers=admin_headers)
    assert res1.status_code == 201
    cert1 = res1.json()
    assert cert1["certificate_id"].startswith("CERT-2025-")
    assert len(cert1["hmac_signature"]) == 64
    assert f"cert_id={cert1['certificate_id']}" in cert1["qr_payload"]
    assert f"sig={cert1['hmac_signature']}" in cert1["qr_payload"]

    # Second certificate without ID generates a distinct unique ID
    res2 = client.post(
        "/api/v1/certificates",
        json={**payload, "student_name": "Nikolai Petrov"},
        headers=admin_headers,
    )
    assert res2.status_code == 201
    assert res2.json()["certificate_id"] != cert1["certificate_id"]


def test_certificate_qr_and_pdf_issuance_verify_end_to_end(
    client, admin_headers, user_headers, seed_test_data
):
    inst_id = seed_test_data["institution_id"]
    create_res = client.post(
        "/api/v1/certificates",
        json={
            "student_name": "Clara Oswald",
            "institution_id": inst_id,
            "course_name": "Bachelor of Science in Physics",
            "degree_level": "Undergraduate",
            "graduation_year": 2025,
            "issue_date": "2025-07-01",
            "grade_or_marks": "First Class",
        },
        headers=admin_headers,
    )
    assert create_res.status_code == 201
    cert = create_res.json()
    cert_db_id = cert["id"]
    cert_uid = cert["certificate_id"]
    sig = cert["hmac_signature"]

    # RBAC: regular user / unauthenticated cannot fetch issued PDF or QR
    client.cookies.clear()
    assert client.get(f"/api/v1/certificates/{cert_db_id}/qr").status_code == 401
    assert (
        client.get(f"/api/v1/certificates/{cert_db_id}/pdf", headers=user_headers).status_code
        == 403
    )

    # 1. QR PNG endpoint returns decodable PNG pointing to /public-verify?cert_id=...&sig=...
    qr_res = client.get(
        f"/api/v1/certificates/{cert_db_id}/qr", headers=admin_headers
    )
    assert qr_res.status_code == 200
    assert qr_res.headers["content-type"] == "image/png"

    nparr = np.frombuffer(qr_res.content, np.uint8)
    img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    detected, raw_qr, parsed = QRVerificationService.decode_qr(img_bgr)
    assert detected is True
    assert "/public-verify" in raw_qr
    assert parsed["parsed_cert_id"] == cert_uid
    assert parsed["parsed_sig"] == sig

    # 2. Issued Certificate PDF endpoint returns valid PDF that verifies as VERIFIED
    pdf_res = client.get(
        f"/api/v1/certificates/{cert_db_id}/pdf", headers=admin_headers
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    verify_res = client.post(
        "/api/v1/verify/direct",
        files={"file": (f"Certificate_{cert_uid}.pdf", pdf_res.content, "application/pdf")},
    )
    assert verify_res.status_code == 200
    v_data = verify_res.json()
    assert v_data["final_status"] == "VERIFIED"
    assert v_data["extracted_fields"]["certificate_id"] == cert_uid
    qr_chk = [c for c in v_data["individual_checks"] if c["check_type"] == "QR_CODE"]
    assert len(qr_chk) == 1
    assert qr_chk[0]["status"] == "PASS"
    assert "HMAC-SHA256" in qr_chk[0]["details"]


def test_tampered_hmac_signature_detected_in_uploaded_pdf_and_public_lookup(
    client, admin_headers, db_session, seed_test_data
):
    inst_id = seed_test_data["institution_id"]
    create_res = client.post(
        "/api/v1/certificates",
        json={
            "student_name": "Grace Hopper",
            "institution_id": inst_id,
            "course_name": "Master of Science in Computing",
            "degree_level": "Postgraduate",
            "graduation_year": 2025,
            "issue_date": "2025-05-10",
            "grade_or_marks": "Distinction",
        },
        headers=admin_headers,
    )
    assert create_res.status_code == 201
    cert = create_res.json()
    cert_uid = cert["certificate_id"]
    valid_sig = cert["hmac_signature"]

    # 1. Public lookup with valid HMAC sig -> VERIFIED + signature_status=VALID
    ok_lookup = client.get(
        f"/api/v1/public/lookup?certificate_id={cert_uid}&sig={valid_sig}"
    )
    assert ok_lookup.status_code == 200
    assert ok_lookup.json()["verification_status"] == "VERIFIED"
    assert ok_lookup.json()["signature_status"] == "VALID"
    assert ok_lookup.json()["signature_valid"] is True

    # 2. Public lookup with tampered HMAC sig -> SUSPICIOUS + signature_status=INVALID
    bad_sig = "0" * 64
    bad_lookup = client.get(
        f"/api/v1/public/lookup?certificate_id={cert_uid}&sig={bad_sig}"
    )
    assert bad_lookup.status_code == 200
    assert bad_lookup.json()["verification_status"] == "SUSPICIOUS"
    assert bad_lookup.json()["signature_status"] == "INVALID"
    assert bad_lookup.json()["signature_valid"] is False

    # 3. Verification attempts are recorded in audit_logs
    logs_res = client.get(
        "/api/v1/users/audit-logs?action=PUBLIC_VERIFY_LOOKUP",
        headers=admin_headers,
    )
    assert logs_res.status_code == 200
    logs = logs_res.json()
    assert any(cert_uid in log["details"] and "sig=VALID" in log["details"] for log in logs)
    assert any(cert_uid in log["details"] and "sig=INVALID" in log["details"] for log in logs)

    # 4. Uploaded PDF carrying a forged QR HMAC signature is flagged SUSPICIOUS
    db_cert = (
        db_session.query(TrustedCertificate)
        .filter(TrustedCertificate.certificate_id == cert_uid)
        .first()
    )
    # Build forged certificate object without persisting tampered sig to DB
    forged_cert = TrustedCertificate(
        certificate_id=db_cert.certificate_id,
        student_name=db_cert.student_name,
        institution_id=db_cert.institution_id,
        course_name=db_cert.course_name,
        degree_level=db_cert.degree_level,
        graduation_year=db_cert.graduation_year,
        issue_date=db_cert.issue_date,
        grade_or_marks=db_cert.grade_or_marks,
        hmac_signature=bad_sig,
        qr_payload=f"http://localhost:3000/public-verify?cert_id={cert_uid}&sig={bad_sig}",
    )
    forged_cert.institution = db_cert.institution
    forged_pdf = CertificatePDFGenerator.generate_pdf(forged_cert)

    verify_forged = client.post(
        "/api/v1/verify/direct",
        files={"file": ("forged_qr.pdf", forged_pdf, "application/pdf")},
    )
    assert verify_forged.status_code == 200
    forged_data = verify_forged.json()
    assert forged_data["final_status"] == "SUSPICIOUS"
    qr_chk = [c for c in forged_data["individual_checks"] if c["check_type"] == "QR_CODE"]
    assert qr_chk[0]["status"] == "FAIL"

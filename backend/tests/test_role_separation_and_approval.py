from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "sample_data" / "generated_samples"


def test_verifier_registration_pending_until_admin_approval(client, seed_test_data, admin_headers):
    inst_vtu_id = seed_test_data["institution_id_vtu"]

    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dean.vtu@vtu.edu",
            "password": "VerifierUser99!",
            "full_name": "VTU Registrar",
            "role": "VERIFIER",
            "institution_id": inst_vtu_id,
            "organization": "VTU",
            "designation": "Registrar",
            "verification_notes": "Emp ID VTU-REG-01",
        },
    )
    assert reg_res.status_code == 201
    created = reg_res.json()
    assert created["role"] == "VERIFIER"
    assert created["approval_status"] == "PENDING"
    assert created["is_active"] is False

    # Pending verifier cannot log in
    blocked_login = client.post(
        "/api/v1/auth/login",
        json={"email": "dean.vtu@vtu.edu", "password": "VerifierUser99!"},
    )
    assert blocked_login.status_code == 403
    assert "pending" in blocked_login.json()["detail"].lower()

    # Pending queue contains the applicant (admin only)
    pending_list = client.get("/api/v1/users/pending-verifiers", headers=admin_headers)
    assert pending_list.status_code == 200
    assert any(u["id"] == created["id"] for u in pending_list.json())

    # Approve verifier and confirm institution binding
    approve_res = client.post(
        f"/api/v1/users/{created['id']}/approve",
        json={"approve": True, "institution_id": inst_vtu_id},
        headers=admin_headers,
    )
    assert approve_res.status_code == 200
    approved = approve_res.json()
    assert approved["approval_status"] == "APPROVED"
    assert approved["is_active"] is True
    assert approved["institution_id"] == inst_vtu_id

    # Now verifier can log in
    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "dean.vtu@vtu.edu", "password": "VerifierUser99!"},
    )
    assert ok_login.status_code == 200


def test_student_registration_active_immediately_and_restricted(client, seed_test_data, user_headers):
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "student.new@mit.edu",
            "password": "StudentPass99!",
            "full_name": "New Student",
            "role": "USER",
            "organization": "MIT",
        },
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["role"] == "USER"
    assert reg_res.json()["approval_status"] == "APPROVED"
    assert reg_res.json()["is_active"] is True

    # Registering as ADMIN publicly must still downgrade to USER
    admin_attempt = client.post(
        "/api/v1/auth/register",
        json={
            "email": "spoof.admin@mit.edu",
            "password": "StudentPass99!",
            "full_name": "Spoof Admin",
            "role": "ADMIN",
        },
    )
    assert admin_attempt.status_code == 201
    assert admin_attempt.json()["role"] == "USER"

    # Student blocked from registry listing, issuance, QR/PDF endpoints
    assert client.get("/api/v1/certificates", headers=user_headers).status_code == 403
    assert (
        client.get(f"/api/v1/certificates/{seed_test_data['cert_valid_id']}/qr", headers=user_headers).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/certificates",
            json={
                "student_name": "Student Self Issue",
                "institution_id": seed_test_data["institution_id"],
                "course_name": "CS",
                "graduation_year": 2024,
            },
            headers=user_headers,
        ).status_code
        == 403
    )


def test_verifier_institution_scoping_and_admin_exclusion(
    client, seed_test_data, verifier_headers, admin_headers
):
    mit_id = seed_test_data["institution_id"]
    vtu_id = seed_test_data["institution_id_vtu"]
    vtu_cert_id = seed_test_data["cert_revoked_id"]

    # Verifier excluded from admin-only endpoints
    assert client.get("/api/v1/users", headers=verifier_headers).status_code == 403
    assert client.get("/api/v1/users/pending-verifiers", headers=verifier_headers).status_code == 403
    assert client.get("/api/v1/users/audit-logs", headers=verifier_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/institutions",
            json={"code": "NEW-UNIV", "name": "New University"},
            headers=verifier_headers,
        ).status_code
        == 403
    )

    # Verifier only lists MIT-TEST certificates (their college), not VTU-TEST
    list_res = client.get("/api/v1/certificates", headers=verifier_headers)
    assert list_res.status_code == 200
    certs = list_res.json()
    assert len(certs) >= 1
    assert all(c["institution_id"] == mit_id for c in certs)

    # Verifier cannot view, update, QR-download, or revoke another college's cert
    assert client.get(f"/api/v1/certificates/{vtu_cert_id}", headers=verifier_headers).status_code == 403
    assert client.get(f"/api/v1/certificates/{vtu_cert_id}/qr", headers=verifier_headers).status_code == 403
    assert client.get(f"/api/v1/certificates/{vtu_cert_id}/pdf", headers=verifier_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/revocations",
            json={"certificate_uid": "CERT-2022-7719", "reason": "Unauthorized revoke"},
            headers=verifier_headers,
        ).status_code
        == 403
    )

    # Verifier cannot issue under another college's institution_id
    cross_issue = client.post(
        "/api/v1/certificates",
        json={
            "student_name": "Cross College",
            "institution_id": vtu_id,
            "course_name": "Physics",
            "degree_level": "Postgraduate",
            "graduation_year": 2025,
            "issue_date": "2025-05-15",
        },
        headers=verifier_headers,
    )
    assert cross_issue.status_code == 403

    # Verifier CAN issue under their own MIT-TEST institution and tracks issued_by_user_id
    own_issue = client.post(
        "/api/v1/certificates",
        json={
            "student_name": "MIT Graduate",
            "institution_id": mit_id,
            "course_name": "M.Sc. Computer Science",
            "degree_level": "Postgraduate",
            "graduation_year": 2025,
            "issue_date": "2025-05-15",
        },
        headers=verifier_headers,
    )
    assert own_issue.status_code == 201
    own_cert_id = own_issue.json()["id"]

    # Verifier cannot delete even their own cert (admin only)
    assert client.delete(f"/api/v1/certificates/{own_cert_id}", headers=verifier_headers).status_code == 403
    assert client.delete(f"/api/v1/certificates/{own_cert_id}", headers=admin_headers).status_code == 204

    # CSV import rejects foreign college rows with 403 and accepts own-college CSV
    csv_foreign = (
        "certificate_id,student_name,institution_code,course_name,graduation_year\n"
        "CERT-MIT-CSV-1,Local Student,MIT-TEST,B.Tech CS,2024\n"
        "CERT-VTU-CSV-1,Foreign Student,VTU-TEST,B.E. CS,2024\n"
    )
    csv_res_forbidden = client.post(
        "/api/v1/certificates/import-csv",
        files={"file": ("scoped.csv", csv_foreign.encode("utf-8"), "text/csv")},
        headers=verifier_headers,
    )
    assert csv_res_forbidden.status_code == 403

    csv_own = (
        "certificate_id,student_name,institution_code,course_name,graduation_year\n"
        "CERT-MIT-CSV-2,Local Student Two,MIT-TEST,B.Tech CS,2024\n"
    )
    csv_res_ok = client.post(
        "/api/v1/certificates/import-csv",
        files={"file": ("own_college.csv", csv_own.encode("utf-8"), "text/csv")},
        headers=verifier_headers,
    )
    assert csv_res_ok.status_code == 200
    assert csv_res_ok.json()["imported_count"] == 1


def test_dashboard_stats_role_scoped(
    client, seed_test_data, user_headers, verifier_headers, admin_headers
):
    pdf_path = SAMPLES_DIR / "authentic_certificate.pdf"
    with open(pdf_path, "rb") as f:
        res_stu = client.post(
            "/api/v1/verify/direct",
            files={"file": ("authentic_certificate.pdf", f, "application/pdf")},
            headers=user_headers,
        )
    assert res_stu.status_code == 200
    assert res_stu.json()["final_status"] == "VERIFIED"

    with open(pdf_path, "rb") as f:
        res_ver = client.post(
            "/api/v1/verify/direct",
            files={"file": ("authentic_certificate.pdf", f, "application/pdf")},
            headers=verifier_headers,
        )
    assert res_ver.status_code == 200
    assert res_ver.json()["final_status"] == "VERIFIED"

    issue_res = client.post(
        "/api/v1/certificates",
        json={
            "certificate_id": "CERT-VER-9001",
            "student_name": "Issued By Verifier",
            "institution_id": seed_test_data["institution_id"],
            "course_name": "AI Engineering",
            "degree_level": "Undergraduate",
            "graduation_year": 2025,
            "issue_date": "2025-05-15",
        },
        headers=verifier_headers,
    )
    assert issue_res.status_code == 201

    student_stats = client.get("/api/v1/stats/dashboard", headers=user_headers).json()
    assert student_stats["viewer_role"] == "USER"
    assert student_stats["total_verifications"] == 1
    assert student_stats["verified_count"] == 1
    assert "CERT-2024-8841" in student_stats["verified_certificate_numbers"]

    verifier_stats = client.get("/api/v1/stats/dashboard", headers=verifier_headers).json()
    assert verifier_stats["viewer_role"] == "VERIFIER"
    assert verifier_stats["verified_by_me_count"] == 1
    assert verifier_stats["issued_certificates_count"] == 2  # CERT-2024-8841 (MIT) + CERT-VER-9001

    admin_stats = client.get("/api/v1/stats/dashboard", headers=admin_headers).json()
    assert admin_stats["viewer_role"] == "ADMIN"
    assert admin_stats["total_verifications"] == 2
    assert admin_stats["total_trusted_certificates"] == 3

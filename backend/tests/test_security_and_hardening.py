from pathlib import Path
import pytest
from app.config import DEFAULT_DEV_SECRET, Settings
from app.core.rate_limiter import rate_limiter


SAMPLES_DIR = Path(__file__).resolve().parent.parent / "sample_data" / "generated_samples"


def test_cookie_auth_login_me_and_logout(client, seed_test_data):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin_test@certiverify.com", "password": "AdminPass123!"},
    )
    assert login_res.status_code == 200
    assert "certiverify_session" in login_res.cookies

    # /auth/me works via HttpOnly cookie without explicit Authorization header
    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "admin_test@certiverify.com"

    # Logout clears session cookie
    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200
    me_after = client.get("/api/v1/auth/me")
    assert me_after.status_code == 401


def test_privilege_escalation_blocked_on_register(client):
    res_admin = client.post(
        "/api/v1/auth/register",
        json={
            "email": "escalate_admin@certiverify.com",
            "password": "Password123!",
            "full_name": "Escalation Admin Tester",
            "role": "ADMIN",
        },
    )
    assert res_admin.status_code == 201
    assert res_admin.json()["role"] == "USER"

    res_verifier = client.post(
        "/api/v1/auth/register",
        json={
            "email": "escalate_verifier@certiverify.com",
            "password": "Password123!",
            "full_name": "Escalation Verifier Tester",
            "role": "VERIFIER",
            "organization": "Example University",
        },
    )
    assert res_verifier.status_code == 201
    assert res_verifier.json()["role"] == "VERIFIER"
    assert res_verifier.json()["approval_status"] == "PENDING"
    assert res_verifier.json()["is_active"] is False

    login_pending = client.post(
        "/api/v1/auth/login",
        json={"email": "escalate_verifier@certiverify.com", "password": "Password123!"},
    )
    assert login_pending.status_code == 403


def test_weak_password_rejected_on_register(client):
    for bad_pw in ("short", "alllettersonly", "12345678"):
        res = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"weak_{bad_pw}@certiverify.com",
                "password": bad_pw,
                "full_name": "Weak Password User",
            },
        )
        assert res.status_code == 422


def test_login_brute_force_lockout(client, seed_test_data):
    rate_limiter.reset()
    for _ in range(5):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "admin_test@certiverify.com", "password": "WrongPassword1"},
        )
        assert r.status_code == 401

    locked = client.post(
        "/api/v1/auth/login",
        json={"email": "admin_test@certiverify.com", "password": "AdminPass123!"},
    )
    assert locked.status_code == 429
    assert "Retry-After" in locked.headers


def test_idor_protection_on_user_verifications_and_history(client, seed_test_data):
    # Create User A and User B
    client.post(
        "/api/v1/auth/register",
        json={"email": "usera@certiverify.com", "password": "Password123!", "full_name": "User A"},
    )
    client.post(
        "/api/v1/auth/register",
        json={"email": "userb@certiverify.com", "password": "Password123!", "full_name": "User B"},
    )
    tok_a = client.post(
        "/api/v1/auth/login",
        json={"email": "usera@certiverify.com", "password": "Password123!"},
    ).json()["access_token"]
    tok_b = client.post(
        "/api/v1/auth/login",
        json={"email": "userb@certiverify.com", "password": "Password123!"},
    ).json()["access_token"]
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    # Clear cookies on test client so Bearer headers dictate identity
    client.cookies.clear()

    pdf_path = SAMPLES_DIR / "authentic_certificate.pdf"
    with open(pdf_path, "rb") as f:
        up = client.post(
            "/api/v1/documents/upload",
            files={"file": ("authentic_certificate.pdf", f, "application/pdf")},
            headers=hdr_a,
        )
    assert up.status_code == 200
    doc_id = up.json()["document_id"]

    # User B cannot trigger verification on User A's document
    assert client.post(f"/api/v1/verify/document/{doc_id}", headers=hdr_b).status_code == 403

    # User A verifies their own document
    ver = client.post(f"/api/v1/verify/document/{doc_id}", headers=hdr_a)
    assert ver.status_code == 200
    ver_id = ver.json()["verification_id"]

    # Anonymous and User B cannot read User A's result or download PDF
    assert client.get(f"/api/v1/verify/result/{ver_id}").status_code == 401
    assert client.get(f"/api/v1/verify/result/{ver_id}", headers=hdr_b).status_code == 403
    assert client.get(f"/api/v1/reports/verification/{ver_id}/pdf", headers=hdr_b).status_code == 403

    # History requires auth and scopes User B to empty list while User A sees their verification
    assert client.get("/api/v1/verify/history").status_code == 401
    assert client.get("/api/v1/verify/history", headers=hdr_b).json() == []
    hist_a = client.get("/api/v1/verify/history", headers=hdr_a).json()
    assert len(hist_a) == 1
    assert hist_a[0]["verification_id"] == ver_id


def test_path_traversal_filename_sanitized(client):
    pdf_path = SAMPLES_DIR / "authentic_certificate.pdf"
    with open(pdf_path, "rb") as f:
        res = client.post(
            "/api/v1/documents/upload",
            files={"file": ("../../etc/passwd.pdf", f, "application/pdf")},
        )
    assert res.status_code == 200
    assert "/" not in res.json()["original_filename"]
    assert "\\" not in res.json()["original_filename"]
    assert res.json()["original_filename"] == "passwd.pdf"


def test_certificates_registry_requires_verifier_or_admin(
    client, seed_test_data, admin_headers, user_headers
):
    anon_res = client.get("/api/v1/certificates")
    assert anon_res.status_code == 401

    student_res = client.get("/api/v1/certificates", headers=user_headers)
    assert student_res.status_code == 403

    admin_certs = client.get("/api/v1/certificates", headers=admin_headers).json()
    assert any(c["student_email"] == "alice@mit.edu" for c in admin_certs)


def test_security_headers_and_cors_strict(client):
    res = client.get("/health", headers={"Origin": "https://evil.example"})
    assert res.status_code == 200
    assert res.json()["database"] == "connected"
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("access-control-allow-origin") is None

    ok_cors = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert ok_cors.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_institution_rejects_javascript_url(client, admin_headers):
    res = client.post(
        "/api/v1/institutions",
        json={
            "code": "XSS-INST",
            "name": "XSS Test University",
            "website": "javascript:alert(1)",
            "country": "India",
        },
        headers=admin_headers,
    )
    assert res.status_code == 422


def test_production_settings_validation():
    bad_secret = Settings(
        ENVIRONMENT="production",
        DEBUG=False,
        SECRET_KEY=DEFAULT_DEV_SECRET,
        DATABASE_URL="postgresql+psycopg2://u:p@localhost:5432/db",
        CORS_ORIGINS=["https://verify.example.edu"],
    )
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        bad_secret.validate_production_settings()

    bad_cors = Settings(
        ENVIRONMENT="production",
        DEBUG=False,
        SECRET_KEY="a" * 40,
        DATABASE_URL="postgresql+psycopg2://u:p@localhost:5432/db",
        CORS_ORIGINS=["*"],
    )
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        bad_cors.validate_production_settings()

    valid_prod = Settings(
        ENVIRONMENT="production",
        DEBUG=False,
        SECRET_KEY="a" * 40,
        DATABASE_URL="postgres://u:p@localhost:5432/db",
        CORS_ORIGINS=["https://verify.example.edu"],
    )
    assert valid_prod.DATABASE_URL == "postgresql+psycopg2://u:p@localhost:5432/db"
    assert (
        Settings(DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/db").DATABASE_URL
        == "postgresql+psycopg2://u:p@localhost:5432/db"
    )
    valid_prod.validate_production_settings()


def test_bootstrap_initial_admin_idempotent(client, db_session, seed_test_data, monkeypatch):
    from sqlalchemy.orm import sessionmaker
    from app import main as app_main
    from app.models.user import User, UserRole

    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=db_session.get_bind())
    monkeypatch.setattr(app_main, "SessionLocal", TestSession)
    monkeypatch.setattr(app_main.settings, "AUTO_SEED_DEMO_DATA", False)
    monkeypatch.setattr(app_main.settings, "BOOTSTRAP_ADMIN_EMAIL", "boot_admin@certiverify.com")
    monkeypatch.setattr(app_main.settings, "BOOTSTRAP_ADMIN_PASSWORD", "BootAdmin123!")
    monkeypatch.setattr(app_main.settings, "BOOTSTRAP_ADMIN_NAME", "Bootstrapped Admin")

    app_main._bootstrap_and_optional_seed()
    app_main._bootstrap_and_optional_seed()  # second run must be idempotent

    db = TestSession()
    try:
        admins = db.query(User).filter(User.email == "boot_admin@certiverify.com").all()
        assert len(admins) == 1
        assert admins[0].role == UserRole.ADMIN
        assert admins[0].is_active is True
    finally:
        db.close()

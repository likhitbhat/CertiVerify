import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import datetime, timezone

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.database import Base, get_db
from app.main import app
from app.models.user import User, UserRole
from app.models.institution import Institution
from app.models.certificate import TrustedCertificate
from app.models.revocation import CertificateRevocation
from app.core.security import get_password_hash, create_access_token
from app.core.rate_limiter import rate_limiter

# In-memory test SQLite DB with StaticPool
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture(autouse=True)
def clean_db():
    rate_limiter.reset()
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    rate_limiter.reset()

@pytest.fixture
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()

@pytest.fixture
def client():
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

@pytest.fixture
def seed_test_data():
    db = TestingSessionLocal()
    try:
        # Institution
        inst = Institution(
            code="MIT-TEST",
            name="Massachusetts Institute of Technology",
            website="https://mit.edu",
            country="United States",
            is_verified=True
        )
        inst_vtu = Institution(
            code="VTU-TEST",
            name="Visvesvaraya Technological University",
            country="India",
            is_verified=True
        )
        db.add_all([inst, inst_vtu])
        db.commit()

        # Admin User
        admin = User(
            email="admin_test@certiverify.com",
            full_name="Test Admin",
            hashed_password=get_password_hash("AdminPass123!"),
            role=UserRole.ADMIN,
            approval_status="APPROVED",
            is_active=True
        )
        # Verifier User (bound to MIT-TEST)
        verifier = User(
            email="verifier_test@certiverify.com",
            full_name="Test Verifier",
            hashed_password=get_password_hash("VerifierPass123!"),
            role=UserRole.VERIFIER,
            institution_id=inst.id,
            approval_status="APPROVED",
            is_active=True
        )
        # Regular User
        regular = User(
            email="user_test@certiverify.com",
            full_name="Test Regular User",
            hashed_password=get_password_hash("UserPass123!"),
            role=UserRole.USER,
            approval_status="APPROVED",
            is_active=True
        )
        db.add_all([admin, verifier, regular])
        db.commit()

        # Trusted Certificate
        cert = TrustedCertificate(
            certificate_id="CERT-2024-8841",
            student_name="Alice Johnson",
            student_email="alice@mit.edu",
            institution_id=inst.id,
            course_name="Bachelor of Technology in Computer Science",
            degree_level="Undergraduate",
            graduation_year=2024,
            issue_date="2024-06-15",
            grade_or_marks="First Class with Distinction",
            qr_payload="certiverify://verify?cert_id=CERT-2024-8841",
            is_active=True
        )
        # Revoked Certificate
        cert_revoked = TrustedCertificate(
            certificate_id="CERT-2022-7719",
            student_name="Rajesh Kumar",
            student_email="rajesh@vtu.edu",
            institution_id=inst_vtu.id,
            course_name="Bachelor of Engineering in Information Science",
            degree_level="Undergraduate",
            graduation_year=2022,
            issue_date="2022-08-10",
            grade_or_marks="First Class",
            is_active=False
        )
        db.add_all([cert, cert_revoked])
        db.commit()

        # Revocation Record
        rev = CertificateRevocation(
            certificate_id=cert_revoked.id,
            certificate_uid="CERT-2022-7719",
            reason="Academic disciplinary cancellation",
            revoked_by_user_id=admin.id,
            revoked_at=datetime.now(timezone.utc)
        )
        db.add(rev)
        db.commit()

        # Extract primitive IDs before session close
        data = {
            "admin_id": admin.id,
            "verifier_id": verifier.id,
            "user_id": regular.id,
            "institution_id": inst.id,
            "institution_id_vtu": inst_vtu.id,
            "cert_valid_id": cert.id,
            "cert_revoked_id": cert_revoked.id
        }
        return data
    finally:
        db.close()

@pytest.fixture
def admin_headers(seed_test_data):
    token = create_access_token(seed_test_data["admin_id"], role=UserRole.ADMIN.value)
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def verifier_headers(seed_test_data):
    token = create_access_token(seed_test_data["verifier_id"], role=UserRole.VERIFIER.value)
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def user_headers(seed_test_data):
    token = create_access_token(seed_test_data["user_id"], role=UserRole.USER.value)
    return {"Authorization": f"Bearer {token}"}

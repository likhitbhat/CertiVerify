from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.core.security import get_password_hash
from app.database import Base, SessionLocal, engine
import app.models  # noqa: F401 - Register all models for Base.metadata
from app.models.certificate import TrustedCertificate
from app.models.institution import Institution
from app.models.user import User, UserRole
from app.services.hmac_service import compute_certificate_hmac_for_record
from app.routers import (
    auth,
    certificates,
    institutions,
    public,
    reports,
    revocations,
    stats,
    upload,
    users,
    verify,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("certiverify")


def _ensure_runtime_schema_and_backfill() -> None:
    """Adds new columns safely to pre-existing SQLite dev DBs and backfills defaults."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    if "users" in tables:
        user_cols = {c["name"] for c in inspector.get_columns("users")}
        with engine.begin() as conn:
            if "institution_id" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN institution_id INTEGER"))
                conn.execute(
                    text("CREATE INDEX IF NOT EXISTS ix_users_institution_id ON users(institution_id)")
                )
            if "approval_status" not in user_cols:
                conn.execute(
                    text("ALTER TABLE users ADD COLUMN approval_status VARCHAR(20) DEFAULT 'APPROVED' NOT NULL")
                )
            if "designation" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN designation VARCHAR(150)"))
            if "verification_notes" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN verification_notes VARCHAR(500)"))

    if "trusted_certificates" in tables:
        cols = {c["name"] for c in inspector.get_columns("trusted_certificates")}
        with engine.begin() as conn:
            if "hmac_signature" not in cols:
                conn.execute(
                    text("ALTER TABLE trusted_certificates ADD COLUMN hmac_signature VARCHAR(64)")
                )
                conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_trusted_certificates_hmac_signature "
                        "ON trusted_certificates(hmac_signature)"
                    )
                )
            if "issued_by_user_id" not in cols:
                conn.execute(
                    text("ALTER TABLE trusted_certificates ADD COLUMN issued_by_user_id INTEGER")
                )
                conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_trusted_certificates_issued_by_user_id "
                        "ON trusted_certificates(issued_by_user_id)"
                    )
                )

    db = SessionLocal()
    try:
        missing = (
            db.query(TrustedCertificate)
            .filter(TrustedCertificate.hmac_signature.is_(None))
            .all()
        )
        for cert in missing:
            cert.hmac_signature = compute_certificate_hmac_for_record(cert)

        # Ensure any pre-existing active demo verifier without an institution gets linked to the first institution
        first_inst = db.query(Institution).order_by(Institution.id.asc()).first()
        if first_inst:
            unassigned_verifiers = (
                db.query(User)
                .filter(
                    User.role == UserRole.VERIFIER,
                    User.is_active.is_(True),
                    User.approval_status == "APPROVED",
                    User.institution_id.is_(None),
                )
                .all()
            )
            for v in unassigned_verifiers:
                v.institution_id = first_inst.id

        db.commit()
    finally:
        db.close()


def _bootstrap_and_optional_seed() -> None:
    """Safely bootstraps an initial admin or optional demo data when configured via env."""
    if not settings.AUTO_SEED_DEMO_DATA and not (
        settings.BOOTSTRAP_ADMIN_EMAIL and settings.BOOTSTRAP_ADMIN_PASSWORD
    ):
        return

    is_postgres = not settings.DATABASE_URL.startswith("sqlite")
    lock_conn = engine.connect() if is_postgres else None
    try:
        if lock_conn is not None:
            lock_conn.execute(text("SELECT pg_advisory_lock(948201)"))

        if settings.AUTO_SEED_DEMO_DATA:
            from sample_data.seed_db import seed_database
            seed_database()

        if settings.BOOTSTRAP_ADMIN_EMAIL and settings.BOOTSTRAP_ADMIN_PASSWORD:
            admin_email = settings.BOOTSTRAP_ADMIN_EMAIL.strip().lower()
            db = SessionLocal()
            try:
                existing = db.query(User).filter(User.email == admin_email).first()
                if not existing:
                    db.add(
                        User(
                            email=admin_email,
                            full_name=settings.BOOTSTRAP_ADMIN_NAME.strip() or "System Administrator",
                            hashed_password=get_password_hash(settings.BOOTSTRAP_ADMIN_PASSWORD),
                            role=UserRole.ADMIN,
                            organization="CertiVerify Administration",
                            approval_status="APPROVED",
                            is_active=True,
                        )
                    )
                    db.commit()
                    logger.info("Bootstrapped initial ADMIN account: %s", admin_email)
            except IntegrityError:
                db.rollback()
            finally:
                db.close()
    finally:
        if lock_conn is not None:
            try:
                lock_conn.execute(text("SELECT pg_advisory_unlock(948201)"))
            finally:
                lock_conn.close()


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    settings.validate_production_settings()
    Base.metadata.create_all(bind=engine)
    _ensure_runtime_schema_and_backfill()
    _bootstrap_and_optional_seed()
    yield
    engine.dispose()


app = FastAPI(
    title="CertiVerify: AI-Powered Certificate Verification System",
    description="Production-ready academic credential authenticity verification API.",
    version=settings.VERSION,
    docs_url=None if settings.is_production and not settings.DEBUG else "/docs",
    redoc_url=None if settings.is_production and not settings.DEBUG else "/redoc",
    openapi_url=None if settings.is_production and not settings.DEBUG else "/openapi.json",
    lifespan=lifespan,
)

# Compression
app.add_middleware(GZipMiddleware, minimum_size=500)

# CORS Configuration (strict explicit origins; no wildcard with credentials)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


# Security Headers & Cache-Control Middleware
@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["X-XSS-Protection"] = "0"
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )

    path = request.url.path
    if any(
        path.startswith(prefix)
        for prefix in (
            f"{settings.API_V1_STR}/auth",
            f"{settings.API_V1_STR}/users",
            f"{settings.API_V1_STR}/verify",
            f"{settings.API_V1_STR}/reports",
        )
    ):
        response.headers["Cache-Control"] = "no-store"
    return response


# Global Exception Handler (hide internals in non-debug/production)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled server error on %s", request.url.path, exc_info=True)
    detail = f"Internal server error: {str(exc)}" if settings.DEBUG else "Internal server error."
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": detail},
    )


# Include Routers with API prefix
v1_prefix = settings.API_V1_STR
app.include_router(auth.router, prefix=v1_prefix)
app.include_router(upload.router, prefix=v1_prefix)
app.include_router(verify.router, prefix=v1_prefix)
app.include_router(public.router, prefix=v1_prefix)
app.include_router(certificates.router, prefix=v1_prefix)
app.include_router(institutions.router, prefix=v1_prefix)
app.include_router(revocations.router, prefix=v1_prefix)
app.include_router(reports.router, prefix=v1_prefix)
app.include_router(stats.router, prefix=v1_prefix)
app.include_router(users.router, prefix=v1_prefix)


@app.get("/health", tags=["System"])
def health_check():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "degraded",
                "service": settings.PROJECT_NAME,
                "version": settings.VERSION,
                "database": "unavailable",
            },
        )
    finally:
        db.close()

    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "database": db_status,
    }


@app.get("/", tags=["System"])
def root():
    return {
        "message": "CertiVerify API is operational.",
        "version": settings.VERSION,
    }

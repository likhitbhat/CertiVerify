import json
import os
from pathlib import Path
from typing import List, Optional, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DEV_SECRET = "super-secret-certiverify-cryptographic-signing-key-2026"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", str(BASE_DIR.parent / ".env")),
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "CertiVerify"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = False

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", DEFAULT_DEV_SECRET)
    CERT_HMAC_SECRET: Optional[str] = os.getenv("CERT_HMAC_SECRET") or None
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    COOKIE_NAME: str = "certiverify_session"
    COOKIE_SECURE: Optional[bool] = None
    COOKIE_SAMESITE: str = "lax"
    FRONTEND_BASE_URL: str = os.getenv("FRONTEND_BASE_URL", "http://localhost:3000")

    # Rate limiting & brute-force protection
    RATE_LIMIT_ENABLED: bool = True
    AUTH_RATE_LIMIT_PER_MINUTE: int = 15
    UPLOAD_RATE_LIMIT_PER_MINUTE: int = 20
    PUBLIC_RATE_LIMIT_PER_MINUTE: int = 60
    MAX_LOGIN_FAILURES: int = 5
    LOGIN_LOCKOUT_SECONDS: int = 300

    # Database: Supports PostgreSQL, falls back gracefully to SQLite for local development
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'certiverify.db'}",
    )

    # Upload storage
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    MAX_UPLOAD_SIZE_MB: int = 15
    ALLOWED_EXTENSIONS: List[str] = ["pdf", "png", "jpg", "jpeg"]

    # OCR Settings
    TESSERACT_CMD: str = os.getenv(
        "TESSERACT_CMD",
        r"C:\Program Files\Tesseract-OCR\tesseract.exe" if os.name == "nt" else "/usr/bin/tesseract",
    )

    # Optional Startup Seeding (for PaaS tiers without interactive shell, e.g. Render Free)
    BOOTSTRAP_ADMIN_EMAIL: Optional[str] = None
    BOOTSTRAP_ADMIN_PASSWORD: Optional[str] = None
    BOOTSTRAP_ADMIN_NAME: str = "System Administrator"
    AUTO_SEED_DEMO_DATA: bool = False

    # CORS (Explicit trusted origins only; no wildcard with credentials)
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        if not isinstance(v, str):
            return v
        if v.startswith("postgres://"):
            return "postgresql+psycopg2://" + v[len("postgres://"):]
        if v.startswith("postgresql+psycopg://"):
            return "postgresql+psycopg2://" + v[len("postgresql+psycopg://"):]
        if v.startswith("postgresql://"):
            return "postgresql+psycopg2://" + v[len("postgresql://"):]
        return v

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            stripped = v.strip()
            if stripped.startswith("["):
                return json.loads(stripped)
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return v

    @property
    def hmac_signing_key(self) -> str:
        return self.CERT_HMAC_SECRET or self.SECRET_KEY

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.strip().lower() == "production"

    @property
    def cookie_secure_flag(self) -> bool:
        if self.COOKIE_SECURE is not None:
            return self.COOKIE_SECURE
        return self.is_production

    def validate_production_settings(self) -> None:
        if not self.is_production:
            return
        if self.DEBUG:
            raise RuntimeError("DEBUG must be False in production.")
        if not self.SECRET_KEY or self.SECRET_KEY == DEFAULT_DEV_SECRET or len(self.SECRET_KEY) < 32:
            raise RuntimeError(
                "SECRET_KEY must be explicitly set to a strong >=32-character secret in production."
            )
        if "*" in self.CORS_ORIGINS:
            raise RuntimeError("CORS_ORIGINS cannot contain '*' in production.")
        if self.DATABASE_URL.startswith("sqlite"):
            raise RuntimeError(
                "SQLite is not recommended for production; supply a PostgreSQL DATABASE_URL."
            )


settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

"""Application configuration and environment variable validation."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env in local development if present; Vercel injects env vars directly.
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = _BACKEND_DIR / ".env"
if _ENV_FILE.exists():
    load_dotenv(dotenv_path=_ENV_FILE, override=False)


class ConfigurationError(RuntimeError):
    """Raised when mandatory application configuration is missing or invalid."""


def normalize_postgres_url(raw_url: str) -> str:
    """Normalize a PostgreSQL URL to use SQLAlchemy's Psycopg 3 driver."""
    url = raw_url.strip()
    if not url:
        raise ConfigurationError(
            "DATABASE_URL is missing. Set a valid Neon PostgreSQL connection string."
        )
    if url.lower().startswith("sqlite"):
        raise ConfigurationError(
            "SQLite is not permitted. Configure DATABASE_URL with Neon PostgreSQL."
        )
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    if url.startswith("postgresql+psycopg://"):
        return url
    raise ConfigurationError(
        "Unsupported DATABASE_URL scheme. Expected postgresql:// for Neon PostgreSQL."
    )


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings loaded from environment variables."""

    database_url: str
    direct_database_url: str
    gemini_api_key: str
    gemini_model: str
    jwt_secret_key: str
    jwt_algorithm: str
    jwt_expire_minutes: int
    frontend_origins: tuple[str, ...]
    environment: str
    is_production: bool
    is_vercel: bool
    max_request_bytes: int

    def require_gemini_api_key(self) -> str:
        """Return GEMINI_API_KEY or raise ConfigurationError if unset."""
        if not self.gemini_api_key or self.gemini_api_key == "your_gemini_api_key_here":
            raise ConfigurationError(
                "GEMINI_API_KEY is not configured on the backend. "
                "Set GEMINI_API_KEY in your environment variables."
            )
        return self.gemini_api_key

    def require_jwt_secret(self) -> str:
        """Return JWT_SECRET_KEY or raise ConfigurationError if unset."""
        if not self.jwt_secret_key or len(self.jwt_secret_key) < 16:
            raise ConfigurationError(
                "JWT_SECRET_KEY is missing or too short (minimum 16 characters)."
            )
        return self.jwt_secret_key


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and validate application settings from environment variables."""
    environment = os.getenv("ENVIRONMENT", "development").strip().lower()
    is_production = environment == "production"
    is_vercel = os.getenv("VERCEL", "").strip() == "1"

    raw_db_url = os.getenv("DATABASE_URL", "").strip()
    raw_direct_url = os.getenv("DIRECT_DATABASE_URL", "").strip()

    database_url = normalize_postgres_url(raw_db_url) if raw_db_url else ""
    direct_database_url = (
        normalize_postgres_url(raw_direct_url) if raw_direct_url else database_url
    )

    jwt_secret = os.getenv("JWT_SECRET_KEY", "").strip()
    if is_production and not database_url:
        raise ConfigurationError("DATABASE_URL must be set in production.")
    if is_production and (not jwt_secret or len(jwt_secret) < 16):
        raise ConfigurationError(
            "JWT_SECRET_KEY must be set (at least 16 chars) in production."
        )

    raw_origins = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000").strip()
    parsed_origins = tuple(
        origin.strip().rstrip("/")
        for origin in raw_origins.split(",")
        if origin.strip()
    )
    if not parsed_origins:
        parsed_origins = ("http://localhost:3000",)

    return Settings(
        database_url=database_url,
        direct_database_url=direct_database_url,
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
        or "gemini-3.5-flash-lite",
        jwt_secret_key=jwt_secret,
        jwt_algorithm="HS256",
        jwt_expire_minutes=int(os.getenv("JWT_EXPIRE_MINUTES", "10080")),  # 7 days
        frontend_origins=parsed_origins,
        environment=environment,
        is_production=is_production,
        is_vercel=is_vercel,
        max_request_bytes=int(os.getenv("MAX_REQUEST_BYTES", "1048576")),  # 1 MB
    )

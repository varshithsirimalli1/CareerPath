"""SQLAlchemy 2.x database engine and session management for Neon PostgreSQL."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import ConfigurationError, get_settings


class Base(DeclarativeBase):
    """Declarative base class for all ORM models."""


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """Create or return the singleton SQLAlchemy engine for Neon PostgreSQL."""
    global _engine
    if _engine is not None:
        return _engine

    settings = get_settings()
    if not settings.database_url:
        raise ConfigurationError(
            "DATABASE_URL is not configured. Set a Neon PostgreSQL connection string."
        )

    engine_kwargs: dict = {
        "pool_pre_ping": True,
        "future": True,
    }
    if settings.is_vercel:
        # Neon's -pooler endpoint uses PgBouncer; a small per-container pool reuses TLS sockets across warm requests.
        engine_kwargs["pool_size"] = 2
        engine_kwargs["max_overflow"] = 3
        engine_kwargs["pool_recycle"] = 180
    else:
        engine_kwargs["pool_size"] = 5
        engine_kwargs["max_overflow"] = 10
        engine_kwargs["pool_recycle"] = 300

    _engine = create_engine(settings.database_url, **engine_kwargs)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the sessionmaker bound to the Neon PostgreSQL engine."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def check_database_health() -> tuple[bool, str]:
    """Verify live database connectivity using a lightweight query."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "connected"
    except ConfigurationError as exc:
        return False, str(exc)
    except Exception:
        return False, "database connection failed"


def reset_engine_cache() -> None:
    """Reset cached engine/sessionmaker (primarily used in tests)."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None

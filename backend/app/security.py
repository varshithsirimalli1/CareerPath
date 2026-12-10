"""Authentication, password hashing, JWT tokens, HttpOnly cookies, and CSRF protection."""

from __future__ import annotations

import hmac
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Cookie, Depends, Header, HTTPException, Request, Response, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.database import get_db
from app.models import User

ACCESS_COOKIE_NAME = "careerpath_access_token"
CSRF_HEADER_NAME = "x-csrf-token"


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plain-text password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except Exception:
        return False


def create_access_token(user_id: str, csrf_token: str | None = None) -> tuple[str, str]:
    """Create a signed JWT embedding user_id and an associated CSRF token claim."""
    settings = get_settings()
    secret = settings.require_jwt_secret()
    csrf_value = csrf_token or secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": user_id,
        "csrf": csrf_value,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "access",
    }
    token = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return token, csrf_value


def decode_access_token(token: str) -> dict:
    """Decode and validate a signed JWT."""
    settings = get_settings()
    secret = settings.require_jwt_secret()
    try:
        payload = jwt.decode(token, secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication session.",
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token payload.",
        )
    return payload


def set_auth_cookies(response: Response, token: str) -> None:
    """Set the HttpOnly session cookie with environment-appropriate SameSite/Secure flags."""
    settings = get_settings()
    max_age = settings.jwt_expire_minutes * 60
    is_https = settings.is_production or settings.is_vercel
    samesite = "none" if is_https else "lax"
    secure = is_https
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=max_age,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    """Clear the HttpOnly authentication cookie."""
    settings = get_settings()
    is_https = settings.is_production or settings.is_vercel
    samesite = "none" if is_https else "lax"
    secure = is_https
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
    )


def _extract_token(
    cookie_token: str | None,
    authorization: str | None,
) -> tuple[str, bool]:
    """Return (jwt_token, used_cookie_auth)."""
    if cookie_token:
        return cookie_token, True
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip(), False
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Please log in.",
    )


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    cookie_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE_NAME),
    authorization: str | None = Header(default=None),
) -> User:
    """Authenticate the request from HttpOnly cookie (with CSRF check on writes) or Bearer token."""
    token, used_cookie = _extract_token(cookie_token, authorization)
    payload = decode_access_token(token)

    # Enforce CSRF token verification on cookie-authenticated state-changing requests.
    if used_cookie and request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        header_csrf = request.headers.get(CSRF_HEADER_NAME, "").strip()
        expected_csrf = str(payload.get("csrf", ""))
        if not header_csrf or not expected_csrf or not hmac.compare_digest(header_csrf, expected_csrf):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF validation failed. Please refresh and try again.",
            )

    user = (
        db.query(User)
        .options(joinedload(User.profile))
        .filter(User.id == payload["sub"])
        .first()
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account no longer exists.",
        )
    return user

"""Authentication and account lifecycle endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import User
from app.rate_limit import auth_rate_limiter, get_client_ip
from app.schemas import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    StudentProfileResponse,
    UserResponse,
)
from app.security import (
    ACCESS_COOKIE_NAME,
    clear_auth_cookies,
    create_access_token,
    decode_access_token,
    get_current_user,
    hash_password,
    set_auth_cookies,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _build_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        created_at=user.created_at,
        has_profile=user.profile is not None,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Register a new student account and start an authenticated session."""
    auth_rate_limiter.check(f"register:{get_client_ip(request)}")

    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        name=payload.name,
        email=normalized_email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token, csrf_token = create_access_token(user.id)
    set_auth_cookies(response, token)

    return AuthResponse(
        user=_build_user_response(user),
        csrf_token=csrf_token,
        message="Account created successfully.",
    )


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Authenticate an existing student and issue an HttpOnly session cookie."""
    auth_rate_limiter.check(f"login:{get_client_ip(request)}")

    normalized_email = payload.email.strip().lower()
    user = (
        db.query(User)
        .options(joinedload(User.profile))
        .filter(User.email == normalized_email)
        .first()
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token, csrf_token = create_access_token(user.id)
    set_auth_cookies(response, token)

    return AuthResponse(
        user=_build_user_response(user),
        csrf_token=csrf_token,
        message="Logged in successfully.",
        profile=StudentProfileResponse.model_validate(user.profile)
        if user.profile
        else None,
    )


@router.post("/logout")
def logout(response: Response) -> dict:
    """End the current user session."""
    clear_auth_cookies(response)
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=AuthResponse)
def get_me(
    current_user: User = Depends(get_current_user),
    cookie_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE_NAME),
    authorization: str | None = Header(default=None),
) -> AuthResponse:
    """Return the authenticated student's profile summary and active CSRF token."""
    raw_token = cookie_token or (
        authorization[7:].strip()
        if authorization and authorization.lower().startswith("bearer ")
        else ""
    )
    payload = decode_access_token(raw_token) if raw_token else {}
    csrf_token = str(payload.get("csrf", ""))
    return AuthResponse(
        user=_build_user_response(current_user),
        csrf_token=csrf_token,
        message="Session active.",
        profile=StudentProfileResponse.model_validate(current_user.profile)
        if current_user.profile
        else None,
    )


@router.delete("/account")
def delete_account(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Permanently delete the authenticated user and all associated data."""
    db.delete(current_user)
    db.commit()
    clear_auth_cookies(response)
    return {"message": "Account and all associated data deleted permanently."}

"""Student academic and technical profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import StudentProfile, User
from app.schemas import StudentProfilePayload, StudentProfileResponse
from app.security import get_current_user

router = APIRouter(prefix="/api/profile", tags=["Student Profile"])


def _upsert_profile(
    db: Session, user: User, payload: StudentProfilePayload
) -> StudentProfile:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    data = payload.model_dump()
    if profile is None:
        profile = StudentProfile(user_id=user.id, **data)
        db.add(profile)
    else:
        for field, value in data.items():
            setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("", response_model=StudentProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProfileResponse:
    """Fetch the authenticated student's onboarding profile."""
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found. Complete onboarding first.",
        )
    return StudentProfileResponse.model_validate(profile)


@router.post("", response_model=StudentProfileResponse, status_code=status.HTTP_201_CREATED)
def create_or_update_profile(
    payload: StudentProfilePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProfileResponse:
    """Create or update the authenticated student's profile."""
    profile = _upsert_profile(db, current_user, payload)
    return StudentProfileResponse.model_validate(profile)


@router.put("", response_model=StudentProfileResponse)
def update_profile(
    payload: StudentProfilePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProfileResponse:
    """Update the authenticated student's profile."""
    profile = _upsert_profile(db, current_user, payload)
    return StudentProfileResponse.model_validate(profile)

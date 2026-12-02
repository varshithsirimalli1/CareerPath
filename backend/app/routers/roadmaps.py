"""Roadmap retrieval, version switching, and deletion endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Roadmap, User
from app.schemas import RoadmapResponse
from app.security import get_current_user

router = APIRouter(prefix="/api/roadmaps", tags=["Roadmaps"])


@router.get("", response_model=list[RoadmapResponse])
def list_roadmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RoadmapResponse]:
    """Return all saved roadmaps for the authenticated student, newest version first."""
    items = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == current_user.id)
        .order_by(Roadmap.version.desc(), Roadmap.created_at.desc())
        .all()
    )
    return [RoadmapResponse.model_validate(r) for r in items]


@router.get("/{roadmap_id}", response_model=RoadmapResponse)
def get_roadmap(
    roadmap_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapResponse:
    """Return a specific roadmap owned by the authenticated student."""
    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == current_user.id)
        .first()
    )
    if roadmap is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap not found.",
        )
    return RoadmapResponse.model_validate(roadmap)


@router.post("/{roadmap_id}/activate", response_model=RoadmapResponse)
def activate_roadmap(
    roadmap_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapResponse:
    """Set a previously generated roadmap version as the active roadmap."""
    target = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == current_user.id)
        .first()
    )
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap not found.",
        )

    db.query(Roadmap).filter(
        Roadmap.user_id == current_user.id,
        Roadmap.status == "active",
    ).update({"status": "archived"})
    target.status = "active"
    db.commit()
    db.refresh(target)
    return RoadmapResponse.model_validate(target)


@router.delete("/{roadmap_id}")
def delete_roadmap(
    roadmap_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Delete a roadmap owned by the authenticated student."""
    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == current_user.id)
        .first()
    )
    if roadmap is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap not found.",
        )

    was_active = roadmap.status == "active"
    db.delete(roadmap)
    db.commit()

    if was_active:
        latest = (
            db.query(Roadmap)
            .filter(Roadmap.user_id == current_user.id)
            .order_by(Roadmap.version.desc())
            .first()
        )
        if latest is not None:
            latest.status = "active"
            db.commit()

    return {"message": "Roadmap deleted successfully."}

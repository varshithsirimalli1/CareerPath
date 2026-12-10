"""Career path catalog exploration endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CareerPath
from app.schemas import CareerPathResponse
from app.seed_careers import seed_career_paths

router = APIRouter(prefix="/api/careers", tags=["Careers"])
_careers_seeded = False


def _ensure_seeded(db: Session) -> None:
    global _careers_seeded
    if _careers_seeded:
        return
    count = db.query(CareerPath.id).count()
    if count == 0:
        seed_career_paths(db)
    _careers_seeded = True


@router.get("", response_model=list[CareerPathResponse])
def list_careers(
    category: str | None = Query(default=None, max_length=80),
    search: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
) -> list[CareerPathResponse]:
    """List active B.Tech career paths with optional category and search filters."""
    _ensure_seeded(db)
    query = db.query(CareerPath).filter(CareerPath.is_active.is_(True))

    if category and category.strip().lower() != "all":
        query = query.filter(CareerPath.category == category.strip())

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                CareerPath.title.ilike(term),
                CareerPath.description.ilike(term),
                CareerPath.category.ilike(term),
            )
        )

    items = query.order_by(CareerPath.category, CareerPath.title).all()
    return [CareerPathResponse.model_validate(item) for item in items]


@router.get("/{career_id}", response_model=CareerPathResponse)
def get_career(
    career_id: str,
    db: Session = Depends(get_db),
) -> CareerPathResponse:
    """Fetch full details for a single career path."""
    _ensure_seeded(db)
    item = (
        db.query(CareerPath)
        .filter(CareerPath.id == career_id, CareerPath.is_active.is_(True))
        .first()
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Career path not found.",
        )
    return CareerPathResponse.model_validate(item)

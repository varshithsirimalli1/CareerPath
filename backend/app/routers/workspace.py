"""Combined workspace bootstrap endpoint to eliminate multi-request waterfalls."""

from __future__ import annotations

from fastapi import APIRouter, Cookie, Depends, Header
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Roadmap, SavedProject, User
from app.routers.auth import _build_user_response
from app.routers.progress import compute_progress_summary
from app.schemas import (
    RoadmapResponse,
    SavedProjectResponse,
    StudentProfileResponse,
    WorkspaceResponse,
)
from app.security import ACCESS_COOKIE_NAME, decode_access_token, get_current_user

router = APIRouter(prefix="/api/workspace", tags=["Workspace"])


@router.get("", response_model=WorkspaceResponse)
def get_workspace(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    cookie_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE_NAME),
    authorization: str | None = Header(default=None),
) -> WorkspaceResponse:
    """Return user, profile, roadmaps, progress summary, and saved projects in a single round-trip."""
    raw_token = cookie_token or (
        authorization[7:].strip()
        if authorization and authorization.lower().startswith("bearer ")
        else ""
    )
    payload = decode_access_token(raw_token) if raw_token else {}
    csrf_token = str(payload.get("csrf", ""))

    roadmaps = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == current_user.id)
        .order_by(Roadmap.version.desc(), Roadmap.created_at.desc())
        .all()
    )
    active_roadmap = next((r for r in roadmaps if r.status == "active"), None) or (
        roadmaps[0] if roadmaps else None
    )

    saved_projects = (
        db.query(SavedProject)
        .filter(SavedProject.user_id == current_user.id)
        .order_by(SavedProject.created_at.desc())
        .all()
    )

    progress = compute_progress_summary(
        db=db,
        user_id=current_user.id,
        roadmap=active_roadmap,
        saved_projects=saved_projects,
    )

    return WorkspaceResponse(
        user=_build_user_response(current_user),
        csrf_token=csrf_token,
        profile=StudentProfileResponse.model_validate(current_user.profile)
        if current_user.profile
        else None,
        roadmaps=[RoadmapResponse.model_validate(r) for r in roadmaps],
        progress=progress,
        saved_projects=[SavedProjectResponse.model_validate(p) for p in saved_projects],
    )

"""Saved projects management endpoints."""

from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SavedProject, User
from app.schemas import ProjectCompleteRequest, SavedProjectResponse, SaveProjectRequest
from app.security import get_current_user

router = APIRouter(prefix="/api/projects", tags=["Projects"])


def _slugify_project_title(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.strip().lower()).strip("-")
    return slug[:150] or "project"


@router.get("", response_model=list[SavedProjectResponse])
def list_saved_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SavedProjectResponse]:
    """List all projects saved by the authenticated student."""
    items = (
        db.query(SavedProject)
        .filter(SavedProject.user_id == current_user.id)
        .order_by(SavedProject.created_at.desc())
        .all()
    )
    return [SavedProjectResponse.model_validate(p) for p in items]


@router.post("/save", response_model=SavedProjectResponse, status_code=status.HTTP_201_CREATED)
def save_project(
    payload: SaveProjectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedProjectResponse:
    """Save a recommended project to the student's workspace."""
    project_dict = payload.project.model_dump()
    project_key = _slugify_project_title(payload.project.title)

    existing = (
        db.query(SavedProject)
        .filter(
            SavedProject.user_id == current_user.id,
            SavedProject.project_key == project_key,
        )
        .first()
    )
    if existing is not None:
        existing.project_json = project_dict
        db.commit()
        db.refresh(existing)
        return SavedProjectResponse.model_validate(existing)

    saved = SavedProject(
        user_id=current_user.id,
        project_key=project_key,
        project_json=project_dict,
        is_completed=False,
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)
    return SavedProjectResponse.model_validate(saved)


@router.put("/{project_id}/complete", response_model=SavedProjectResponse)
def toggle_project_completion(
    project_id: str,
    payload: ProjectCompleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedProjectResponse:
    """Mark a saved project as completed or in-progress."""
    saved = (
        db.query(SavedProject)
        .filter(SavedProject.id == project_id, SavedProject.user_id == current_user.id)
        .first()
    )
    if saved is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved project not found.",
        )

    saved.is_completed = payload.is_completed
    saved.completed_at = datetime.now(timezone.utc) if payload.is_completed else None
    db.commit()
    db.refresh(saved)
    return SavedProjectResponse.model_validate(saved)


@router.delete("/{project_id}")
def delete_saved_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Remove a project from the student's saved projects."""
    saved = (
        db.query(SavedProject)
        .filter(SavedProject.id == project_id, SavedProject.user_id == current_user.id)
        .first()
    )
    if saved is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved project not found.",
        )
    db.delete(saved)
    db.commit()
    return {"message": "Saved project removed."}

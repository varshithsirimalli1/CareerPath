"""Learning milestone progress tracking endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Roadmap, RoadmapProgress, SavedProject, User
from app.schemas import (
    ProgressItemResponse,
    ProgressSummaryResponse,
    ProgressToggleRequest,
)
from app.security import get_current_user

router = APIRouter(prefix="/api/progress", tags=["Progress"])


def _extract_valid_milestone_ids(roadmap_json: dict) -> set[str]:
    ids: set[str] = set()
    for stage in roadmap_json.get("roadmap", []):
        for ms in stage.get("milestones", []):
            ms_id = ms.get("id")
            if ms_id:
                ids.add(str(ms_id))
    return ids


def _get_target_roadmap(
    db: Session, user_id: str, roadmap_id: str | None = None
) -> Roadmap | None:
    if roadmap_id:
        return (
            db.query(Roadmap)
            .filter(Roadmap.id == roadmap_id, Roadmap.user_id == user_id)
            .first()
        )
    active = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == user_id, Roadmap.status == "active")
        .order_by(Roadmap.version.desc())
        .first()
    )
    if active is not None:
        return active
    return (
        db.query(Roadmap)
        .filter(Roadmap.user_id == user_id)
        .order_by(Roadmap.version.desc())
        .first()
    )


def _upsert_progress(
    db: Session,
    user: User,
    payload: ProgressToggleRequest,
) -> RoadmapProgress:
    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.id == payload.roadmap_id, Roadmap.user_id == user.id)
        .first()
    )
    if roadmap is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap not found.",
        )

    valid_ids = _extract_valid_milestone_ids(roadmap.roadmap_json or {})
    if payload.milestone_id not in valid_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid milestone identifier for this roadmap.",
        )

    record = (
        db.query(RoadmapProgress)
        .filter(
            RoadmapProgress.user_id == user.id,
            RoadmapProgress.roadmap_id == roadmap.id,
            RoadmapProgress.milestone_id == payload.milestone_id,
        )
        .first()
    )
    now = datetime.now(timezone.utc) if payload.is_completed else None
    if record is None:
        record = RoadmapProgress(
            user_id=user.id,
            roadmap_id=roadmap.id,
            milestone_id=payload.milestone_id,
            is_completed=payload.is_completed,
            completed_at=now,
        )
        db.add(record)
    else:
        record.is_completed = payload.is_completed
        record.completed_at = now
    db.commit()
    db.refresh(record)
    return record


def compute_progress_summary(
    db: Session,
    user_id: str,
    roadmap: Roadmap | None,
    saved_projects: list[SavedProject],
) -> ProgressSummaryResponse:
    """Compute real-time progress metrics from stored Neon records."""
    completed_projects_count = sum(1 for p in saved_projects if p.is_completed)

    if roadmap is None:
        return ProgressSummaryResponse(
            roadmap_id=None,
            total_milestones=0,
            completed_milestones=0,
            remaining_milestones=0,
            completion_percentage=0.0,
            semester_breakdown=[],
            skill_progress=[],
            completed_projects_count=completed_projects_count,
            saved_projects_count=len(saved_projects),
            completed_milestone_ids=[],
            recent_activity=[],
        )

    progress_rows = (
        db.query(RoadmapProgress)
        .filter(
            RoadmapProgress.user_id == user_id,
            RoadmapProgress.roadmap_id == roadmap.id,
            RoadmapProgress.is_completed.is_(True),
        )
        .order_by(RoadmapProgress.completed_at.desc())
        .all()
    )
    completed_set = {row.milestone_id for row in progress_rows}

    stages = (roadmap.roadmap_json or {}).get("roadmap", [])
    milestone_lookup: dict[str, dict] = {}
    semester_breakdown: list[dict] = []
    total_milestones = 0
    completed_milestones = 0

    for stage in stages:
        milestones = stage.get("milestones", [])
        stage_total = len(milestones)
        stage_done = 0
        for ms in milestones:
            ms_id = str(ms.get("id", ""))
            milestone_lookup[ms_id] = {
                "title": ms.get("title", ms_id),
                "semester": stage.get("semester"),
            }
            if ms_id in completed_set:
                stage_done += 1
        total_milestones += stage_total
        completed_milestones += stage_done
        pct = round((stage_done / stage_total) * 100, 1) if stage_total > 0 else 0.0
        semester_breakdown.append(
            {
                "semester": stage.get("semester"),
                "title": stage.get("title", f"Semester {stage.get('semester')}"),
                "total": stage_total,
                "completed": stage_done,
                "percentage": pct,
            }
        )

    # Calculate skill progress by checking how many semesters mentioning a skill have completed milestones
    skills = (roadmap.roadmap_json or {}).get("skills", [])
    skill_progress: list[dict] = []
    for skill in skills:
        skill_name = skill.get("name", "")
        related_total = 0
        related_done = 0
        for stage in stages:
            stage_skills_lower = {s.lower() for s in stage.get("skills", [])}
            if skill_name.lower() in stage_skills_lower or any(
                skill_name.lower() in s for s in stage_skills_lower
            ):
                milestones = stage.get("milestones", [])
                related_total += len(milestones)
                related_done += sum(
                    1 for ms in milestones if str(ms.get("id", "")) in completed_set
                )
        if related_total == 0:
            pct = (
                round((completed_milestones / total_milestones) * 100, 1)
                if total_milestones > 0
                else 0.0
            )
        else:
            pct = round((related_done / related_total) * 100, 1)
        skill_progress.append(
            {
                "name": skill_name,
                "priority": skill.get("priority", "Medium"),
                "estimated_duration": skill.get("estimated_duration", ""),
                "percentage": pct,
            }
        )

    recent_activity = []
    for row in progress_rows[:8]:
        info = milestone_lookup.get(row.milestone_id, {})
        recent_activity.append(
            {
                "type": "milestone",
                "title": info.get("title", row.milestone_id),
                "semester": info.get("semester"),
                "timestamp": row.completed_at.isoformat() if row.completed_at else None,
            }
        )
    for proj in saved_projects[:5]:
        if proj.is_completed and proj.completed_at:
            recent_activity.append(
                {
                    "type": "project",
                    "title": (proj.project_json or {}).get("title", "Saved Project"),
                    "semester": None,
                    "timestamp": proj.completed_at.isoformat(),
                }
            )
    recent_activity.sort(key=lambda x: x["timestamp"] or "", reverse=True)

    overall_pct = (
        round((completed_milestones / total_milestones) * 100, 1)
        if total_milestones > 0
        else 0.0
    )

    return ProgressSummaryResponse(
        roadmap_id=roadmap.id,
        total_milestones=total_milestones,
        completed_milestones=completed_milestones,
        remaining_milestones=max(0, total_milestones - completed_milestones),
        completion_percentage=overall_pct,
        semester_breakdown=semester_breakdown,
        skill_progress=skill_progress,
        completed_projects_count=completed_projects_count,
        saved_projects_count=len(saved_projects),
        completed_milestone_ids=sorted(completed_set),
        recent_activity=recent_activity[:10],
    )


@router.get("", response_model=ProgressSummaryResponse)
def get_progress_summary(
    roadmap_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProgressSummaryResponse:
    """Compute real-time progress metrics from stored Neon records."""
    roadmap = _get_target_roadmap(db, current_user.id, roadmap_id)
    saved_projects = (
        db.query(SavedProject)
        .filter(SavedProject.user_id == current_user.id)
        .order_by(SavedProject.created_at.desc())
        .all()
    )
    return compute_progress_summary(db, current_user.id, roadmap, saved_projects)


@router.post("/complete", response_model=ProgressItemResponse)
def complete_milestone(
    payload: ProgressToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProgressItemResponse:
    """Mark a roadmap milestone as completed or incomplete."""
    record = _upsert_progress(db, current_user, payload)
    return ProgressItemResponse.model_validate(record)


@router.put("/update", response_model=ProgressItemResponse)
def update_milestone(
    payload: ProgressToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProgressItemResponse:
    """Update milestone completion status."""
    record = _upsert_progress(db, current_user, payload)
    return ProgressItemResponse.model_validate(record)

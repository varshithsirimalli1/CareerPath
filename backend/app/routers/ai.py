"""AI endpoints for roadmap generation, modification, comparison, and career chat."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.config import ConfigurationError
from app.database import get_db
from app.models import CareerPath, ChatHistory, Roadmap, StudentProfile, User
from app.rate_limit import ai_rate_limiter
from app.schemas import (
    CareerComparisonSchema,
    ChatMessageResponse,
    ChatReplySchema,
    ChatRequest,
    CompareCareersRequest,
    GenerateRoadmapRequest,
    ModifyRoadmapRequest,
    RoadmapResponse,
)
from app.security import get_current_user
from app.seed_careers import seed_career_paths
from app.services.gemini_service import AIServiceError, GeminiService, get_gemini_service

router = APIRouter(prefix="/api/ai", tags=["AI Career Guidance"])


def _require_profile(db: Session, user_id: str) -> StudentProfile:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please complete your student onboarding profile before using AI features.",
        )
    return profile


def _resolve_career_path(db: Session, career_identifier: str) -> CareerPath:
    if db.query(CareerPath.id).count() == 0:
        seed_career_paths(db)

    career = (
        db.query(CareerPath)
        .filter(
            (CareerPath.id == career_identifier)
            | (CareerPath.title.ilike(career_identifier.strip()))
        )
        .first()
    )
    if career is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Career path '{career_identifier}' was not found.",
        )
    return career


def _create_roadmap_version(
    db: Session,
    user_id: str,
    career_path_id: str,
    roadmap_dict: dict,
    modification_note: str | None = None,
) -> Roadmap:
    latest = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == user_id)
        .order_by(Roadmap.version.desc())
        .first()
    )
    next_version = (latest.version + 1) if latest else 1

    # Archive previous active roadmaps while preserving them for version history
    db.query(Roadmap).filter(
        Roadmap.user_id == user_id,
        Roadmap.status == "active",
    ).update({"status": "archived"})

    new_roadmap = Roadmap(
        user_id=user_id,
        career_path_id=career_path_id,
        roadmap_json=roadmap_dict,
        version=next_version,
        status="active",
        modification_note=modification_note,
    )
    db.add(new_roadmap)
    db.commit()
    db.refresh(new_roadmap)
    return new_roadmap


@router.post("/generate-roadmap", response_model=RoadmapResponse, status_code=status.HTTP_201_CREATED)
def generate_roadmap(
    payload: GenerateRoadmapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    gemini: GeminiService = Depends(get_gemini_service),
) -> RoadmapResponse:
    """Generate a personalized career roadmap with Gemini and persist it in Neon PostgreSQL."""
    ai_rate_limiter.check(f"ai:{current_user.id}")
    profile = _require_profile(db, current_user.id)

    career_lookup = payload.career_path_id or profile.career_goal
    career_path = _resolve_career_path(db, career_lookup)

    # Keep student's career_goal aligned if a specific career_path_id was chosen
    if payload.career_path_id and profile.career_goal != career_path.title:
        profile.career_goal = career_path.title
        db.commit()

    try:
        generated = gemini.generate_roadmap(profile, career_path)
    except ConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    saved = _create_roadmap_version(
        db=db,
        user_id=current_user.id,
        career_path_id=career_path.id,
        roadmap_dict=generated.model_dump(),
    )
    return RoadmapResponse.model_validate(saved)


@router.post("/modify-roadmap", response_model=RoadmapResponse, status_code=status.HTTP_201_CREATED)
def modify_roadmap(
    payload: ModifyRoadmapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    gemini: GeminiService = Depends(get_gemini_service),
) -> RoadmapResponse:
    """Modify an existing roadmap while preserving the previous version."""
    ai_rate_limiter.check(f"ai:{current_user.id}")
    profile = _require_profile(db, current_user.id)

    if payload.roadmap_id:
        existing = (
            db.query(Roadmap)
            .filter(Roadmap.id == payload.roadmap_id, Roadmap.user_id == current_user.id)
            .first()
        )
    else:
        existing = (
            db.query(Roadmap)
            .filter(Roadmap.user_id == current_user.id, Roadmap.status == "active")
            .order_by(Roadmap.version.desc())
            .first()
        )

    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existing roadmap found to modify. Generate a roadmap first.",
        )

    career_path = _resolve_career_path(db, existing.career_path_id)

    try:
        revised = gemini.modify_roadmap(
            profile=profile,
            career_path=career_path,
            existing_roadmap_json=existing.roadmap_json,
            modification_request=payload.modification_request,
        )
    except ConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    saved = _create_roadmap_version(
        db=db,
        user_id=current_user.id,
        career_path_id=career_path.id,
        roadmap_dict=revised.model_dump(),
        modification_note=payload.modification_request,
    )
    return RoadmapResponse.model_validate(saved)


@router.post("/compare-careers", response_model=CareerComparisonSchema)
def compare_careers(
    payload: CompareCareersRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    gemini: GeminiService = Depends(get_gemini_service),
) -> CareerComparisonSchema:
    """Compare two career paths personalized to the student's profile."""
    ai_rate_limiter.check(f"ai:{current_user.id}")
    if payload.career_a_id == payload.career_b_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select two different career paths to compare.",
        )

    profile = _require_profile(db, current_user.id)
    career_a = _resolve_career_path(db, payload.career_a_id)
    career_b = _resolve_career_path(db, payload.career_b_id)

    try:
        return gemini.compare_careers(profile, career_a, career_b)
    except ConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.get("/chat/history", response_model=list[ChatMessageResponse])
def get_chat_history(
    conversation_id: str = Query(default="default", max_length=64),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatMessageResponse]:
    """Retrieve persisted career doubt chat history for the authenticated student."""
    rows = (
        db.query(ChatHistory)
        .filter(
            ChatHistory.user_id == current_user.id,
            ChatHistory.conversation_id == conversation_id,
        )
        .order_by(ChatHistory.created_at.asc())
        .all()
    )
    return [ChatMessageResponse.model_validate(r) for r in rows]


@router.delete("/chat/history")
def clear_chat_history(
    conversation_id: str = Query(default="default", max_length=64),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Clear a conversation thread for the authenticated student."""
    db.query(ChatHistory).filter(
        ChatHistory.user_id == current_user.id,
        ChatHistory.conversation_id == conversation_id,
    ).delete()
    db.commit()
    return {"message": "Conversation cleared."}


@router.post("/chat", response_model=ChatReplySchema)
def chat_with_mentor(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    gemini: GeminiService = Depends(get_gemini_service),
) -> ChatReplySchema:
    """Ask the AI Career Doubt Assistant using saved profile and active roadmap context."""
    ai_rate_limiter.check(f"ai:{current_user.id}")
    profile = _require_profile(db, current_user.id)

    active_roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == current_user.id, Roadmap.status == "active")
        .order_by(Roadmap.version.desc())
        .first()
    )

    history = (
        db.query(ChatHistory)
        .filter(
            ChatHistory.user_id == current_user.id,
            ChatHistory.conversation_id == payload.conversation_id,
        )
        .order_by(ChatHistory.created_at.asc())
        .all()
    )

    try:
        reply = gemini.answer_career_doubt(
            profile=profile,
            active_roadmap_json=active_roadmap.roadmap_json if active_roadmap else None,
            history=history,
            user_message=payload.message,
        )
    except ConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    db.add(
        ChatHistory(
            user_id=current_user.id,
            conversation_id=payload.conversation_id,
            role="user",
            message=payload.message,
        )
    )
    db.add(
        ChatHistory(
            user_id=current_user.id,
            conversation_id=payload.conversation_id,
            role="assistant",
            message=reply.reply,
        )
    )
    db.commit()
    return reply

"""SQLAlchemy 2.x ORM models for CareerPath AI."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class User(Base):
    """Registered student user account."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    profile: Mapped[StudentProfile | None] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    roadmaps: Mapped[list[Roadmap]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    progress_items: Mapped[list[RoadmapProgress]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    saved_projects: Mapped[list[SavedProject]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    chat_messages: Mapped[list[ChatHistory]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class StudentProfile(Base):
    """Academic and technical onboarding profile for a student."""

    __tablename__ = "student_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    student_name: Mapped[str] = mapped_column(String(120), nullable=False)
    engineering_branch: Mapped[str] = mapped_column(String(120), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(40), nullable=False)
    semester: Mapped[int] = mapped_column(Integer, nullable=False)
    career_goal: Mapped[str] = mapped_column(String(120), nullable=False)
    experience_level: Mapped[str] = mapped_column(String(60), nullable=False)
    known_languages: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    technical_skill_level: Mapped[str] = mapped_column(String(60), nullable=False)
    preferred_language: Mapped[str | None] = mapped_column(String(80), nullable=True)
    weekly_learning_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    interests: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    current_challenges: Mapped[str | None] = mapped_column(Text, nullable=True)
    learning_approach: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    user: Mapped[User] = relationship(back_populates="profile")


class CareerPath(Base):
    """Predefined B.Tech career path catalog entry."""

    __tablename__ = "career_paths"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    icon: Mapped[str] = mapped_column(String(60), nullable=False)
    required_skills: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    career_info: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    roadmaps: Mapped[list[Roadmap]] = relationship(back_populates="career_path")


class Roadmap(Base):
    """Versioned AI-generated career roadmap stored per user."""

    __tablename__ = "roadmaps"
    __table_args__ = (
        Index("ix_roadmaps_user_status", "user_id", "status"),
        Index("ix_roadmaps_user_version", "user_id", "version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    career_path_id: Mapped[str] = mapped_column(
        String(80),
        ForeignKey("career_paths.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    roadmap_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    modification_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    user: Mapped[User] = relationship(back_populates="roadmaps")
    career_path: Mapped[CareerPath] = relationship(back_populates="roadmaps")
    progress_items: Mapped[list[RoadmapProgress]] = relationship(
        back_populates="roadmap",
        cascade="all, delete-orphan",
    )


class RoadmapProgress(Base):
    """Per-milestone completion tracking for a user's roadmap."""

    __tablename__ = "roadmap_progress"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "roadmap_id",
            "milestone_id",
            name="uq_roadmap_progress_user_roadmap_milestone",
        ),
        Index("ix_roadmap_progress_roadmap_id", "roadmap_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    roadmap_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        nullable=False,
    )
    milestone_id: Mapped[str] = mapped_column(String(120), nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped[User] = relationship(back_populates="progress_items")
    roadmap: Mapped[Roadmap] = relationship(back_populates="progress_items")


class SavedProject(Base):
    """Projects saved and tracked by a student."""

    __tablename__ = "saved_projects"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "project_key",
            name="uq_saved_projects_user_project_key",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    project_key: Mapped[str] = mapped_column(String(160), nullable=False)
    project_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    user: Mapped[User] = relationship(back_populates="saved_projects")


class ChatHistory(Base):
    """Conversational messages for the AI Career Doubt Assistant."""

    __tablename__ = "chat_history"
    __table_args__ = (
        Index("ix_chat_history_user_conv_created", "user_id", "conversation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    conversation_id: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # "user" | "assistant"
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    user: Mapped[User] = relationship(back_populates="chat_messages")

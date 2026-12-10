"""Pydantic v2 request, response, and AI output validation schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


ALLOWED_BRANCHES = (
    "Computer Science and Engineering",
    "Information Technology",
    "Artificial Intelligence and Machine Learning",
    "Data Science",
    "Electronics and Communication Engineering",
    "Electrical and Electronics Engineering",
    "Mechanical Engineering",
    "Civil Engineering",
    "Other",
)

ALLOWED_YEARS = ("First Year", "Second Year", "Third Year", "Fourth Year")

ALLOWED_EXPERIENCE_LEVELS = (
    "Complete Beginner",
    "Basic Knowledge",
    "Intermediate",
    "Advanced",
)


# ---------------------------------------------------------------------------
# Authentication Schemas
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not any(ch.isalpha() for ch in v):
            raise ValueError("Password must contain at least one letter.")
        if not any(ch.isdigit() for ch in v):
            raise ValueError("Password must contain at least one number.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str
    created_at: datetime
    has_profile: bool = False


class AuthResponse(BaseModel):
    user: UserResponse
    csrf_token: str
    message: str
    profile: StudentProfileResponse | None = None


# ---------------------------------------------------------------------------
# Student Profile Schemas
# ---------------------------------------------------------------------------


class StudentProfilePayload(BaseModel):
    student_name: str = Field(min_length=2, max_length=120)
    engineering_branch: str = Field(min_length=2, max_length=120)
    academic_year: str = Field(min_length=2, max_length=40)
    semester: int = Field(ge=1, le=8)
    career_goal: str = Field(min_length=2, max_length=120)
    experience_level: str = Field(min_length=2, max_length=60)
    known_languages: list[str] = Field(default_factory=list, max_length=20)
    technical_skill_level: str = Field(min_length=2, max_length=60)
    preferred_language: str | None = Field(default=None, max_length=80)
    weekly_learning_hours: int = Field(ge=1, le=80)
    interests: list[str] = Field(min_length=1, max_length=20)
    current_challenges: str | None = Field(default=None, max_length=1000)
    learning_approach: str = Field(min_length=2, max_length=120)

    @field_validator("engineering_branch")
    @classmethod
    def validate_branch(cls, v: str) -> str:
        if v not in ALLOWED_BRANCHES:
            raise ValueError(f"Unsupported engineering branch: {v}")
        return v

    @field_validator("academic_year")
    @classmethod
    def validate_year(cls, v: str) -> str:
        if v not in ALLOWED_YEARS:
            raise ValueError(f"Unsupported academic year: {v}")
        return v

    @field_validator("experience_level", "technical_skill_level")
    @classmethod
    def validate_level(cls, v: str) -> str:
        if v not in ALLOWED_EXPERIENCE_LEVELS:
            raise ValueError(f"Unsupported skill/experience level: {v}")
        return v

    @field_validator("known_languages", "interests")
    @classmethod
    def clean_list_items(cls, v: list[str]) -> list[str]:
        cleaned = []
        seen = set()
        for item in v:
            s = item.strip()
            if s and s.lower() not in seen:
                seen.add(s.lower())
                cleaned.append(s[:60])
        return cleaned


class StudentProfileResponse(StudentProfilePayload):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime


AuthResponse.model_rebuild()


# ---------------------------------------------------------------------------
# Career Catalog Schemas
# ---------------------------------------------------------------------------


class CareerPathResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    category: str
    description: str
    icon: str
    required_skills: list[str]
    career_info: dict
    is_active: bool


# ---------------------------------------------------------------------------
# Gemini Structured Output Schemas
# ---------------------------------------------------------------------------


class MilestoneItemSchema(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=2, max_length=500)


class SemesterStageSchema(BaseModel):
    semester: int = Field(ge=1, le=8)
    title: str = Field(min_length=2, max_length=160)
    objectives: list[str] = Field(min_length=1)
    skills: list[str] = Field(min_length=1)
    topics: list[str] = Field(min_length=1)
    projects: list[str] = Field(default_factory=list)
    milestones: list[MilestoneItemSchema] = Field(min_length=1)


class SkillDetailSchema(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    priority: Literal["High", "Medium", "Low"]
    reason: str = Field(min_length=5)
    topics: list[str] = Field(min_length=1)
    prerequisites: list[str] = Field(default_factory=list)
    estimated_duration: str = Field(min_length=2, max_length=80)
    practical_exercises: list[str] = Field(min_length=1)
    evaluation_criteria: str = Field(min_length=5)


class ProjectIdeaSchema(BaseModel):
    title: str = Field(min_length=2, max_length=140)
    problem_statement: str = Field(min_length=5)
    description: str = Field(min_length=10)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    technologies: list[str] = Field(min_length=1)
    skills_demonstrated: list[str] = Field(min_length=1)
    learning_outcomes: list[str] = Field(min_length=1)
    implementation_steps: list[str] = Field(min_length=2)


class ResourceItemSchema(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    platform: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=80)
    cost_type: Literal["Free", "Paid", "Freemium"]
    url: str | None = None
    why_useful: str = Field(min_length=5)

    @field_validator("url")
    @classmethod
    def validate_optional_url(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            return None
        return cleaned


class InternshipPrepSchema(BaseModel):
    skills_needed_before_applying: list[str] = Field(min_length=1)
    resume_milestones: list[str] = Field(min_length=1)
    github_expectations: list[str] = Field(min_length=1)
    interview_preparation: list[str] = Field(min_length=1)
    communication_skills: list[str] = Field(min_length=1)
    timeline: str = Field(min_length=5)


class MistakeItemSchema(BaseModel):
    mistake: str = Field(min_length=4)
    why_it_happens: str = Field(min_length=4)
    how_to_avoid: str = Field(min_length=4)


class WeeklySessionSchema(BaseModel):
    day_or_block: str = Field(min_length=2, max_length=80)
    focus_area: str = Field(min_length=2, max_length=120)
    activity: str = Field(min_length=4)
    duration_hours: float = Field(ge=0.5, le=24)
    session_type: str = Field(min_length=2, max_length=60)


class GeminiRoadmapSchema(BaseModel):
    career_title: str = Field(min_length=2, max_length=120)
    career_overview: str = Field(min_length=20)
    what_professionals_do: list[str] = Field(min_length=2)
    career_opportunities: list[str] = Field(min_length=2)
    recommended_primary_language: str = Field(min_length=1, max_length=80)
    language_reason: str = Field(min_length=10)
    what_to_learn_first: list[str] = Field(min_length=1)
    what_to_learn_next: list[str] = Field(min_length=1)
    estimated_preparation_timeline: str = Field(min_length=5, max_length=200)
    disclaimer: str = Field(min_length=10)
    roadmap: list[SemesterStageSchema] = Field(min_length=1)
    skills: list[SkillDetailSchema] = Field(min_length=3)
    projects: list[ProjectIdeaSchema] = Field(min_length=5)
    resources: list[ResourceItemSchema] = Field(min_length=3)
    internship_preparation: InternshipPrepSchema
    common_mistakes: list[MistakeItemSchema] = Field(min_length=3)
    weekly_plan: list[WeeklySessionSchema] = Field(min_length=3)
    next_steps: list[str] = Field(min_length=2)


class ComparisonDimensionSchema(BaseModel):
    dimension: str
    career_a_detail: str
    career_b_detail: str


class CareerComparisonSchema(BaseModel):
    career_a: str
    career_b: str
    summary: str
    suitability_for_profile: str
    comparison_matrix: list[ComparisonDimensionSchema] = Field(min_length=4)
    learning_sequence_a: list[str] = Field(min_length=3)
    learning_sequence_b: list[str] = Field(min_length=3)
    project_differences: str
    relevant_subjects: str
    recommendation_note: str


class ChatReplySchema(BaseModel):
    reply: str = Field(min_length=5)
    suggested_followups: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# API Request & Response Schemas for Roadmaps, Progress, Projects, AI
# ---------------------------------------------------------------------------


class GenerateRoadmapRequest(BaseModel):
    career_path_id: str | None = Field(default=None, max_length=80)


class ModifyRoadmapRequest(BaseModel):
    roadmap_id: str | None = Field(default=None, max_length=36)
    modification_request: str = Field(min_length=5, max_length=1000)


class CompareCareersRequest(BaseModel):
    career_a_id: str = Field(min_length=2, max_length=80)
    career_b_id: str = Field(min_length=2, max_length=80)


class ChatRequest(BaseModel):
    conversation_id: str = Field(default="default", min_length=1, max_length=64)
    message: str = Field(min_length=2, max_length=2000)


class RoadmapResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    career_path_id: str
    roadmap_json: dict
    version: int
    status: str
    modification_note: str | None = None
    created_at: datetime
    updated_at: datetime


class ProgressToggleRequest(BaseModel):
    roadmap_id: str = Field(min_length=1, max_length=36)
    milestone_id: str = Field(min_length=1, max_length=120)
    is_completed: bool = True


class ProgressItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    roadmap_id: str
    milestone_id: str
    is_completed: bool
    completed_at: datetime | None = None


class ProgressSummaryResponse(BaseModel):
    roadmap_id: str | None = None
    total_milestones: int
    completed_milestones: int
    remaining_milestones: int
    completion_percentage: float
    semester_breakdown: list[dict]
    skill_progress: list[dict]
    completed_projects_count: int
    saved_projects_count: int
    completed_milestone_ids: list[str]
    recent_activity: list[dict]


class SaveProjectRequest(BaseModel):
    project: ProjectIdeaSchema


class ProjectCompleteRequest(BaseModel):
    is_completed: bool = True


class SavedProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_key: str
    project_json: dict
    is_completed: bool
    completed_at: datetime | None = None
    created_at: datetime


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    role: str
    message: str
    created_at: datetime


class WorkspaceResponse(BaseModel):
    user: UserResponse
    csrf_token: str
    profile: StudentProfileResponse | None = None
    roadmaps: list[RoadmapResponse]
    progress: ProgressSummaryResponse
    saved_projects: list[SavedProjectResponse]

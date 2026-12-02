"""Pytest fixtures for CareerPath AI backend tests."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure `backend/` is importable
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-careerpath-ai-1234567890")
os.environ.setdefault("FRONTEND_ORIGIN", "http://localhost:3000")

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.rate_limit import ai_rate_limiter, auth_rate_limiter  # noqa: E402
from app.schemas import (  # noqa: E402
    CareerComparisonSchema,
    ChatReplySchema,
    GeminiRoadmapSchema,
)
from app.seed_careers import seed_career_paths  # noqa: E402
from app.services.gemini_service import AIServiceError, get_gemini_service  # noqa: E402


def build_sample_roadmap_schema(career_title: str = "Python Developer") -> GeminiRoadmapSchema:
    """Return a valid structured roadmap matching GeminiRoadmapSchema."""
    return GeminiRoadmapSchema.model_validate(
        {
            "career_title": career_title,
            "career_overview": "Python Developers build reliable backend APIs, automation tools, and data-backed services.",
            "what_professionals_do": [
                "Design and maintain RESTful backend APIs",
                "Write automated tests and database queries",
            ],
            "career_opportunities": [
                "Backend Software Engineer",
                "Python Automation & Platform Developer",
            ],
            "recommended_primary_language": "Python",
            "language_reason": "Python provides clear syntax for first-year beginners and powers modern web backends and AI services.",
            "what_to_learn_first": ["Variables, loops, functions", "Problem solving basics"],
            "what_to_learn_next": ["Data structures", "SQL and FastAPI"],
            "estimated_preparation_timeline": "12 to 18 months of consistent college-parallel study (estimate)",
            "disclaimer": "Timelines and recommendations are personalized educational estimates, not job placement guarantees.",
            "roadmap": [
                {
                    "semester": 1,
                    "title": "Programming Fundamentals & Logic",
                    "objectives": ["Build comfort with Python syntax and logic"],
                    "skills": ["Python", "Problem Solving"],
                    "topics": ["Control flow", "Functions", "Lists and dictionaries"],
                    "projects": ["CLI Number Guessing & Quiz App"],
                    "milestones": [
                        {
                            "id": "sem1-ms1",
                            "title": "Complete Python Basics",
                            "description": "Write 25 small programs covering loops and functions.",
                        },
                        {
                            "id": "sem1-ms2",
                            "title": "Build First CLI Tool",
                            "description": "Create a command-line study tracker in Python.",
                        },
                    ],
                },
                {
                    "semester": 2,
                    "title": "Data Structures & Git Workflows",
                    "objectives": ["Learn core data structures and version control"],
                    "skills": ["Data Structures", "Git & GitHub"],
                    "topics": ["Arrays", "Hash maps", "Git branching"],
                    "projects": ["Personal Expense Manager"],
                    "milestones": [
                        {
                            "id": "sem2-ms1",
                            "title": "Master Hash Maps & Stacks",
                            "description": "Solve 30 foundational DSA problems.",
                        },
                    ],
                },
            ],
            "skills": [
                {
                    "name": "Python",
                    "priority": "High",
                    "reason": "Core primary language for backend development.",
                    "topics": ["OOP", "Modules", "Virtual Environments"],
                    "prerequisites": [],
                    "estimated_duration": "8 weeks",
                    "practical_exercises": ["Build a file organizer script"],
                    "evaluation_criteria": "Write clean PEP-8 modules with unit tests.",
                },
                {
                    "name": "SQL",
                    "priority": "High",
                    "reason": "Essential for relational data modeling and backend persistence.",
                    "topics": ["SELECT", "JOINs", "Indexes"],
                    "prerequisites": ["Basic programming"],
                    "estimated_duration": "4 weeks",
                    "practical_exercises": ["Design a student course schema"],
                    "evaluation_criteria": "Write multi-table analytical queries without errors.",
                },
                {
                    "name": "FastAPI",
                    "priority": "Medium",
                    "reason": "Modern Python web framework for structured APIs.",
                    "topics": ["Routing", "Pydantic validation", "Auth"],
                    "prerequisites": ["Python", "SQL"],
                    "estimated_duration": "6 weeks",
                    "practical_exercises": ["Create a CRUD notes API"],
                    "evaluation_criteria": "Deploy a documented API with pytest coverage.",
                },
            ],
            "projects": [
                {
                    "title": f"Project {i}: {career_title} Builder",
                    "problem_statement": "Students need practical portfolio projects.",
                    "description": "Step-by-step practical engineering project aligned to the track.",
                    "difficulty": "Beginner" if i <= 2 else ("Intermediate" if i <= 4 else "Advanced"),
                    "technologies": ["Python", "PostgreSQL"] if i > 1 else ["Python"],
                    "skills_demonstrated": ["Problem Solving", "Clean Architecture"],
                    "learning_outcomes": ["Understand modular design"],
                    "implementation_steps": ["Define requirements", "Implement core logic", "Write tests"],
                }
                for i in range(1, 6)
            ],
            "resources": [
                {
                    "title": "Official Python Documentation",
                    "platform": "Python.org",
                    "category": "Documentation",
                    "cost_type": "Free",
                    "url": "https://docs.python.org",
                    "why_useful": "Authoritative reference for standard library and tutorials.",
                },
                {
                    "title": "FastAPI Tutorial",
                    "platform": "FastAPI",
                    "category": "Documentation",
                    "cost_type": "Free",
                    "url": "https://fastapi.tiangolo.com",
                    "why_useful": "Step-by-step guide to building Python REST APIs.",
                },
                {
                    "title": "NPTEL Programming in Python",
                    "platform": "NPTEL",
                    "category": "Course",
                    "cost_type": "Free",
                    "url": "https://nptel.ac.in",
                    "why_useful": "Academic depth tailored for Indian engineering students.",
                },
            ],
            "internship_preparation": {
                "skills_needed_before_applying": ["Python", "SQL", "Git"],
                "resume_milestones": ["2 deployed projects with READMEs"],
                "github_expectations": ["Consistent commits and clean repo structure"],
                "interview_preparation": ["DSA basics and project walkthroughs"],
                "communication_skills": ["Explain design trade-offs clearly"],
                "timeline": "Start preparing portfolio 4-6 months before summer internship applications.",
            },
            "common_mistakes": [
                {
                    "mistake": "Learning too many languages simultaneously",
                    "why_it_happens": "FOMO from peers and social media",
                    "how_to_avoid": "Commit to one primary language for at least 3 months.",
                },
                {
                    "mistake": "Watching tutorials without coding",
                    "why_it_happens": "Passive comfort",
                    "how_to_avoid": "Build a small project after every module.",
                },
                {
                    "mistake": "Ignoring Git and testing",
                    "why_it_happens": "Focus only on syntax",
                    "how_to_avoid": "Commit every project to GitHub with basic tests.",
                },
            ],
            "weekly_plan": [
                {
                    "day_or_block": "Mon-Tue",
                    "focus_area": "Core Concepts",
                    "activity": "Study syntax and solve guided exercises",
                    "duration_hours": 3.0,
                    "session_type": "Learning",
                },
                {
                    "day_or_block": "Wed-Thu",
                    "focus_area": "Problem Solving",
                    "activity": "Practice coding problems",
                    "duration_hours": 3.0,
                    "session_type": "Practice",
                },
                {
                    "day_or_block": "Weekend",
                    "focus_area": "Project & Revision",
                    "activity": "Build project milestone and review notes",
                    "duration_hours": 4.0,
                    "session_type": "Project",
                },
            ],
            "next_steps": [
                "Set up Python and VS Code",
                "Complete Milestone 1 in Semester 1",
            ],
        }
    )


class FakeGeminiService:
    """Deterministic mock for GeminiService used in automated tests."""

    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail
        self.last_prompt_profile = None

    def generate_roadmap(self, profile, career_path) -> GeminiRoadmapSchema:
        self.last_prompt_profile = profile
        if self.should_fail:
            raise AIServiceError("Simulated Gemini failure")
        return build_sample_roadmap_schema(career_path.title)

    def modify_roadmap(self, profile, career_path, existing_roadmap_json, modification_request):
        if self.should_fail:
            raise AIServiceError("Simulated Gemini failure")
        updated = build_sample_roadmap_schema(career_path.title)
        updated.recommended_primary_language = "Java"
        return updated

    def compare_careers(self, profile, career_a, career_b) -> CareerComparisonSchema:
        if self.should_fail:
            raise AIServiceError("Simulated Gemini failure")
        return CareerComparisonSchema(
            career_a=career_a.title,
            career_b=career_b.title,
            summary=f"Comparing {career_a.title} and {career_b.title} for {profile.engineering_branch}.",
            suitability_for_profile="Both align well depending on whether you prefer data workflows or web systems.",
            comparison_matrix=[
                {"dimension": "Primary Language", "career_a_detail": "Python", "career_b_detail": "Java"},
                {"dimension": "Core Focus", "career_a_detail": "APIs & Automation", "career_b_detail": "Enterprise Backend"},
                {"dimension": "Learning Curve", "career_a_detail": "Beginner friendly", "career_b_detail": "Moderate"},
                {"dimension": "Key Projects", "career_a_detail": "FastAPI services", "career_b_detail": "Spring Boot APIs"},
            ],
            learning_sequence_a=["Python", "SQL", "FastAPI"],
            learning_sequence_b=["Core Java", "OOP", "Spring Boot"],
            project_differences="Python leans toward rapid APIs/data; Java emphasizes typed enterprise services.",
            relevant_subjects="DBMS, OS, Computer Networks, OOP",
            recommendation_note="Choose based on your interest; neither is universally superior.",
        )

    def answer_career_doubt(self, profile, active_roadmap_json, history, user_message) -> ChatReplySchema:
        if self.should_fail:
            raise AIServiceError("Simulated Gemini failure")
        return ChatReplySchema(
            reply=f"Based on your {profile.engineering_branch} Semester {profile.semester} profile, start with fundamentals before rushing.",
            suggested_followups=["What project should I build next?"],
        )


@pytest.fixture()
def db_session():
    """Isolated ephemeral in-memory test database session (never used in production)."""
    test_url = os.getenv("TEST_DATABASE_URL", "")
    if test_url:
        engine = create_engine(test_url, pool_pre_ping=True)
    else:
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    seed_career_paths(session)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def fake_gemini():
    return FakeGeminiService()


class SyncASGITestClient:
    """Version-independent synchronous wrapper over httpx.AsyncClient + ASGITransport."""

    def __init__(self, asgi_app) -> None:
        self._loop = asyncio.new_event_loop()
        self._client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=asgi_app),
            base_url="http://testserver",
        )

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        return self._loop.run_until_complete(self._client.request(method, url, **kwargs))

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs) -> httpx.Response:
        return self.request("PUT", url, **kwargs)

    def delete(self, url: str, **kwargs) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)

    def close(self) -> None:
        self._loop.run_until_complete(self._client.aclose())
        self._loop.close()


@pytest.fixture()
def client(db_session, fake_gemini):
    """FastAPI test client wired with isolated DB and mocked Gemini service."""
    ai_rate_limiter.reset()
    auth_rate_limiter.reset()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_gemini_service] = lambda: fake_gemini

    test_client = SyncASGITestClient(app)
    try:
        yield test_client
    finally:
        test_client.close()

    app.dependency_overrides.clear()


def register_and_get_csrf(client: SyncASGITestClient, name: str, email: str, password: str = "Pass1234"):
    """Helper to register a user (cookie is stored in TestClient) and return CSRF token."""
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf_token"], res.json()["user"]


def create_sample_profile(client: SyncASGITestClient, csrf: str, **overrides):
    """Helper to submit student onboarding profile."""
    payload = {
        "student_name": "Aarav Sharma",
        "engineering_branch": "Computer Science and Engineering",
        "academic_year": "First Year",
        "semester": 1,
        "career_goal": "Python Developer",
        "experience_level": "Complete Beginner",
        "known_languages": [],
        "technical_skill_level": "Complete Beginner",
        "preferred_language": "Python",
        "weekly_learning_hours": 10,
        "interests": ["Backend Development", "Problem Solving"],
        "current_challenges": "New to coding",
        "learning_approach": "Project-based hands-on learning",
    }
    payload.update(overrides)
    res = client.post("/api/profile", json=payload, headers={"X-CSRF-Token": csrf})
    assert res.status_code == 201, res.text
    return res.json()

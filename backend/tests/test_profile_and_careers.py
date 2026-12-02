"""Tests for student profiles, career catalog, and system endpoints."""

from __future__ import annotations

from app.config import ConfigurationError, normalize_postgres_url
from tests.conftest import create_sample_profile, register_and_get_csrf


def test_system_and_health_endpoints(client):
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["service"] == "CareerPath AI API"

    health = client.get("/health")
    assert health.status_code == 200
    assert "database" in health.json()


def test_sqlite_rejected_for_production_database_url():
    try:
        normalize_postgres_url("sqlite:///local.db")
        assert False, "Expected ConfigurationError for sqlite URL"
    except ConfigurationError:
        pass

    normalized = normalize_postgres_url("postgres://user:pass@ep-test.neon.tech/neondb?sslmode=require")
    assert normalized.startswith("postgresql+psycopg://")


def test_career_catalog_listing_and_filtering(client):
    all_res = client.get("/api/careers")
    assert all_res.status_code == 200
    careers = all_res.json()
    assert len(careers) == 28

    gate_res = client.get("/api/careers?category=Competitive+Examinations")
    assert gate_res.status_code == 200
    assert len(gate_res.json()) == 5

    search_res = client.get("/api/careers?search=Python")
    assert search_res.status_code == 200
    assert any(c["id"] == "python-developer" for c in search_res.json())

    single = client.get("/api/careers/data-scientist")
    assert single.status_code == 200
    assert single.json()["title"] == "Data Scientist"


def test_profile_create_get_and_update(client):
    csrf, _ = register_and_get_csrf(client, "Rohan", "rohan@example.com")
    assert client.get("/api/profile").status_code == 404

    created = create_sample_profile(client, csrf)
    assert created["engineering_branch"] == "Computer Science and Engineering"

    fetched = client.get("/api/profile")
    assert fetched.status_code == 200
    assert fetched.json()["semester"] == 1

    updated = client.put(
        "/api/profile",
        headers={"X-CSRF-Token": csrf},
        json={
            "student_name": "Rohan K",
            "engineering_branch": "Electronics and Communication Engineering",
            "academic_year": "Second Year",
            "semester": 3,
            "career_goal": "GATE ECE",
            "experience_level": "Basic Knowledge",
            "known_languages": ["C"],
            "technical_skill_level": "Basic Knowledge",
            "preferred_language": "C",
            "weekly_learning_hours": 15,
            "interests": ["Core Electronics", "GATE"],
            "current_challenges": "Balancing labs",
            "learning_approach": "Exam-oriented PYQs and problem solving",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["career_goal"] == "GATE ECE"
    assert updated.json()["semester"] == 3

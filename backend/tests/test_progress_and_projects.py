"""Tests for progress tracking calculations and saved projects."""

from __future__ import annotations

from tests.conftest import create_sample_profile, register_and_get_csrf


def test_progress_calculation_and_milestone_validation(client):
    csrf, _ = register_and_get_csrf(client, "Progress User", "prog@example.com")
    create_sample_profile(client, csrf)

    roadmap = client.post(
        "/api/ai/generate-roadmap",
        json={"career_path_id": "software-engineer"},
        headers={"X-CSRF-Token": csrf},
    ).json()

    # Initial progress is 0%
    p0 = client.get("/api/progress").json()
    assert p0["total_milestones"] == 3
    assert p0["completed_milestones"] == 0
    assert p0["completion_percentage"] == 0.0

    # Complete 1 milestone -> 33.3%
    res1 = client.post(
        "/api/progress/complete",
        json={
            "roadmap_id": roadmap["id"],
            "milestone_id": "sem1-ms1",
            "is_completed": True,
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert res1.status_code == 200

    p1 = client.get("/api/progress").json()
    assert p1["completed_milestones"] == 1
    assert p1["remaining_milestones"] == 2
    assert p1["completion_percentage"] == 33.3

    # Invalid milestone ID rejected
    bad = client.post(
        "/api/progress/complete",
        json={
            "roadmap_id": roadmap["id"],
            "milestone_id": "non-existent-id",
            "is_completed": True,
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert bad.status_code == 400


def test_save_and_complete_projects(client):
    csrf, _ = register_and_get_csrf(client, "Proj User", "proj@example.com")

    project_payload = {
        "project": {
            "title": "Student GPA Calculator API",
            "problem_statement": "Students want an automated GPA tracker.",
            "description": "A FastAPI + PostgreSQL app to compute semester GPA.",
            "difficulty": "Beginner",
            "technologies": ["Python", "FastAPI", "PostgreSQL"],
            "skills_demonstrated": ["REST APIs", "SQL"],
            "learning_outcomes": ["CRUD design"],
            "implementation_steps": ["Create schema", "Build endpoints", "Write tests"],
        }
    }

    save_res = client.post(
        "/api/projects/save",
        json=project_payload,
        headers={"X-CSRF-Token": csrf},
    )
    assert save_res.status_code == 201
    saved = save_res.json()
    assert saved["is_completed"] is False

    # Mark project completed
    done_res = client.put(
        f"/api/projects/{saved['id']}/complete",
        json={"is_completed": True},
        headers={"X-CSRF-Token": csrf},
    )
    assert done_res.status_code == 200
    assert done_res.json()["is_completed"] is True

    # Progress summary reflects saved & completed project counts
    prog = client.get("/api/progress").json()
    assert prog["saved_projects_count"] == 1
    assert prog["completed_projects_count"] == 1

    # Single-trip workspace endpoint returns user, profile, roadmaps, progress, and saved_projects
    ws_res = client.get("/api/workspace")
    assert ws_res.status_code == 200
    ws = ws_res.json()
    assert ws["user"]["email"] == "proj@example.com"
    assert len(ws["saved_projects"]) == 1
    assert ws["progress"]["completed_projects_count"] == 1

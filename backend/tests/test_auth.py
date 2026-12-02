"""Authentication, cookie/CSRF security, and account lifecycle tests."""

from __future__ import annotations

from tests.conftest import register_and_get_csrf


def test_register_login_me_and_logout(client):
    csrf, user = register_and_get_csrf(client, "Priya Nair", "priya@example.com")
    assert user["email"] == "priya@example.com"
    assert user["has_profile"] is False

    me_res = client.get("/api/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["user"]["id"] == user["id"]

    # Logout clears cookie
    logout_res = client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
    assert logout_res.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    # Login restores session
    login_res = client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "Pass1234"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["email"] == "priya@example.com"


def test_duplicate_email_and_weak_password_rejected(client):
    register_and_get_csrf(client, "User One", "dup@example.com")
    dup = client.post(
        "/api/auth/register",
        json={"name": "User Two", "email": "dup@example.com", "password": "Pass1234"},
    )
    assert dup.status_code == 409

    weak = client.post(
        "/api/auth/register",
        json={"name": "Weak", "email": "weak@example.com", "password": "onlyletters"},
    )
    assert weak.status_code == 422


def test_csrf_required_for_cookie_mutations(client):
    csrf, _ = register_and_get_csrf(client, "CSRF Test", "csrf@example.com")
    # Missing CSRF header must be blocked with 403
    bad_res = client.post(
        "/api/profile",
        json={
            "student_name": "CSRF Test",
            "engineering_branch": "Computer Science and Engineering",
            "academic_year": "First Year",
            "semester": 1,
            "career_goal": "Software Engineer",
            "experience_level": "Complete Beginner",
            "known_languages": [],
            "technical_skill_level": "Complete Beginner",
            "weekly_learning_hours": 8,
            "interests": ["Coding"],
            "learning_approach": "Hands-on",
        },
    )
    assert bad_res.status_code == 403

    # With valid CSRF header it succeeds
    ok_res = client.post(
        "/api/profile",
        headers={"X-CSRF-Token": csrf},
        json={
            "student_name": "CSRF Test",
            "engineering_branch": "Computer Science and Engineering",
            "academic_year": "First Year",
            "semester": 1,
            "career_goal": "Software Engineer",
            "experience_level": "Complete Beginner",
            "known_languages": [],
            "technical_skill_level": "Complete Beginner",
            "weekly_learning_hours": 8,
            "interests": ["Coding"],
            "learning_approach": "Hands-on",
        },
    )
    assert ok_res.status_code == 201


def test_delete_account_removes_user(client):
    csrf, _ = register_and_get_csrf(client, "Delete Me", "delete@example.com")
    del_res = client.delete("/api/auth/account", headers={"X-CSRF-Token": csrf})
    assert del_res.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

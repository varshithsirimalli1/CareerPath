"""Tests for Gemini AI roadmap generation, modification, comparison, chat, and error handling."""

from __future__ import annotations

from unittest.mock import MagicMock

from app.schemas import GeminiRoadmapSchema
from app.services.gemini_service import (
    GeminiService,
    _extract_json_object,
    _normalize_roadmap_milestones,
)
from tests.conftest import (
    build_sample_roadmap_schema,
    create_sample_profile,
    register_and_get_csrf,
)


def test_generate_modify_and_authorization_isolation(client, fake_gemini):
    # User A registers, onboards, generates roadmap
    csrf_a, _ = register_and_get_csrf(client, "Student A", "a@example.com")
    create_sample_profile(client, csrf_a)

    gen_res = client.post(
        "/api/ai/generate-roadmap",
        json={"career_path_id": "python-developer"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert gen_res.status_code == 201
    roadmap_v1 = gen_res.json()
    assert roadmap_v1["version"] == 1
    assert roadmap_v1["status"] == "active"
    assert len(roadmap_v1["roadmap_json"]["projects"]) >= 5

    # Modify roadmap preserves v1 as archived and creates active v2
    mod_res = client.post(
        "/api/ai/modify-roadmap",
        json={
            "roadmap_id": roadmap_v1["id"],
            "modification_request": "I want to switch from Python to Java.",
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    assert mod_res.status_code == 201
    roadmap_v2 = mod_res.json()
    assert roadmap_v2["version"] == 2
    assert roadmap_v2["status"] == "active"
    assert roadmap_v2["roadmap_json"]["recommended_primary_language"] == "Java"

    versions = client.get("/api/roadmaps").json()
    assert len(versions) == 2
    assert any(r["version"] == 1 and r["status"] == "archived" for r in versions)

    # User B cannot read or delete User A's roadmap
    csrf_b, _ = register_and_get_csrf(client, "Student B", "b@example.com")
    assert client.get(f"/api/roadmaps/{roadmap_v2['id']}").status_code == 404
    assert (
        client.delete(
            f"/api/roadmaps/{roadmap_v2['id']}",
            headers={"X-CSRF-Token": csrf_b},
        ).status_code
        == 404
    )


def test_gemini_error_returns_clean_502(client, fake_gemini):
    csrf, _ = register_and_get_csrf(client, "Error Test", "err@example.com")
    create_sample_profile(client, csrf)
    fake_gemini.should_fail = True

    res = client.post(
        "/api/ai/generate-roadmap",
        json={"career_path_id": "data-scientist"},
        headers={"X-CSRF-Token": csrf},
    )
    assert res.status_code == 502
    assert "Simulated Gemini failure" in res.json()["detail"]


def test_compare_careers_and_chat_persistence(client):
    csrf, _ = register_and_get_csrf(client, "Mentor User", "mentor@example.com")
    create_sample_profile(client, csrf)

    cmp_res = client.post(
        "/api/ai/compare-careers",
        json={"career_a_id": "python-developer", "career_b_id": "java-developer"},
        headers={"X-CSRF-Token": csrf},
    )
    assert cmp_res.status_code == 200
    assert cmp_res.json()["career_a"] == "Python Developer"
    assert cmp_res.json()["career_b"] == "Java Developer"

    chat_res = client.post(
        "/api/ai/chat",
        json={"conversation_id": "default", "message": "Should I learn DSA in first year?"},
        headers={"X-CSRF-Token": csrf},
    )
    assert chat_res.status_code == 200
    assert "Semester 1" in chat_res.json()["reply"]

    hist_res = client.get("/api/ai/chat/history?conversation_id=default")
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 2


def test_json_extraction_and_retry_logic():
    fenced = 'Here is your plan:\n```json\n{"hello": "world"}\n```'
    assert _extract_json_object(fenced) == {"hello": "world"}

    sample = build_sample_roadmap_schema("GATE CSE")
    # Force duplicate milestone IDs to test normalization
    sample.roadmap[0].milestones[0].id = "dup"
    sample.roadmap[0].milestones[1].id = "dup"
    normalized = _normalize_roadmap_milestones(sample)
    ids = [m.id for st in normalized.roadmap for m in st.milestones]
    assert len(ids) == len(set(ids))

    # Test _generate_structured retries on malformed JSON and succeeds on 2nd attempt
    service = GeminiService.__new__(GeminiService)
    service._model = "gemini-2.5-flash"
    bad_resp = MagicMock(text="{not valid json")
    good_resp = MagicMock(text=sample.model_dump_json())
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = [bad_resp, good_resp]
    service._client = mock_client

    result = service._generate_structured("prompt", GeminiRoadmapSchema, max_retries=1)
    assert result.career_title == "GATE CSE"
    assert mock_client.models.generate_content.call_count == 2

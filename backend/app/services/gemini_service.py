"""Dedicated Google Gemini AI service for career roadmaps, comparisons, and mentoring."""

from __future__ import annotations

import json
import logging
import re
from typing import TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.config import ConfigurationError, get_settings
from app.models import CareerPath, ChatHistory, StudentProfile
from app.schemas import (
    CareerComparisonSchema,
    ChatReplySchema,
    GeminiRoadmapSchema,
)

logger = logging.getLogger(__name__)

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class AIServiceError(RuntimeError):
    """Safe, user-facing exception raised when AI generation fails."""


SYSTEM_INSTRUCTION = """You are CareerPath AI, an expert B.Tech engineering career mentor and curriculum architect.
Your audience is Indian and global B.Tech engineering students (especially first-year students who may have zero prior coding background, as well as second- to fourth-year students).

Strict Rules:
1. Give practical, structured, realistic, step-by-step career guidance. Never write vague motivational fluff.
2. Respect the student's current semester: do NOT force a student in Semester 3+ to restart from Semester 1; begin from their current semester up to Semester 8.
3. Respect Complete Beginners: if experience_level or technical_skill_level is "Complete Beginner", start with foundational problem-solving, basic computer concepts, and gentle programming fundamentals.
4. Recommend ONE focused primary programming language (or branch-core focus for GATE/core exams). Do NOT tell every student to learn five languages at once.
5. For GATE / Government Technical Examinations, prioritize the student's engineering branch core subjects, Engineering Mathematics, and Previous Year Questions (PYQs) rather than an unrelated software-development roadmap.
6. Never fabricate URLs. Only include a URL in `resources` if it is a well-known, verified official domain (such as https://docs.python.org, https://developer.mozilla.org, https://roadmap.sh, https://nptel.ac.in, https://leetcode.com, https://scikit-learn.org, https://fastapi.tiangolo.com, https://www.postgresql.org/docs/). Otherwise set `url` to null.
7. Never invent salary numbers, job placement guarantees, or exact upcoming exam dates. State clearly in `disclaimer` that timelines and recommendations are personalized estimates, not guarantees.
8. Return strictly valid JSON matching the requested schema.
"""


def _extract_json_object(raw_text: str) -> dict:
    """Safely extract a JSON object from raw model output, stripping markdown fences if present."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Empty response from AI model.")

    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()

    try:
        loaded = json.loads(text)
        if isinstance(loaded, dict):
            return loaded
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidate = text[start : end + 1]
        loaded = json.loads(candidate)
        if isinstance(loaded, dict):
            return loaded

    raise ValueError("Response did not contain a valid JSON object.")


def _normalize_roadmap_milestones(roadmap: GeminiRoadmapSchema) -> GeminiRoadmapSchema:
    """Ensure every milestone across all semester stages has a unique, stable ID."""
    seen: set[str] = set()
    for stage in roadmap.roadmap:
        for idx, ms in enumerate(stage.milestones, start=1):
            clean_id = re.sub(r"[^a-zA-Z0-9_-]+", "-", ms.id.strip()).strip("-")
            if not clean_id or clean_id in seen:
                clean_id = f"sem{stage.semester}-ms{idx}"
            while clean_id in seen:
                clean_id = f"{clean_id}-{idx}"
            ms.id = clean_id[:80]
            seen.add(ms.id)
    return roadmap


def _format_profile_context(profile: StudentProfile) -> str:
    return json.dumps(
        {
            "student_name": profile.student_name,
            "engineering_branch": profile.engineering_branch,
            "academic_year": profile.academic_year,
            "current_semester": profile.semester,
            "career_goal": profile.career_goal,
            "programming_experience": profile.experience_level,
            "known_languages": profile.known_languages,
            "technical_skill_level": profile.technical_skill_level,
            "preferred_language": profile.preferred_language or "None specified",
            "weekly_learning_hours": profile.weekly_learning_hours,
            "interests": profile.interests,
            "current_challenges": profile.current_challenges or "None specified",
            "preferred_learning_approach": profile.learning_approach,
        },
        indent=2,
    )


class GeminiService:
    """Encapsulates all interactions with the Google Gemini API."""

    def __init__(self) -> None:
        settings = get_settings()
        api_key = settings.require_gemini_api_key()
        self._model = settings.gemini_model
        self._client = genai.Client(api_key=api_key)

    def _generate_structured(
        self,
        prompt: str,
        schema_cls: type[SchemaT],
        temperature: float = 0.35,
        max_retries: int = 2,
    ) -> SchemaT:
        """Call Gemini requesting JSON output and validate with Pydantic, retrying on schema or transient errors."""
        current_prompt = prompt
        last_error: Exception | None = None
        fallback_models = [self._model]
        if self._model != "gemini-3-flash-preview":
            fallback_models.append("gemini-3-flash-preview")
        model_idx = 0

        for attempt in range(max_retries + 1):
            active_model = fallback_models[min(model_idx, len(fallback_models) - 1)]
            try:
                response = self._client.models.generate_content(
                    model=active_model,
                    contents=current_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        response_mime_type="application/json",
                        response_schema=schema_cls,
                        temperature=temperature,
                        max_output_tokens=8192,
                        automatic_function_calling=types.AutomaticFunctionCallingConfig(
                            disable=True
                        ),
                    ),
                )
                raw_text = response.text or ""
                parsed_dict = _extract_json_object(raw_text)
                return schema_cls.model_validate(parsed_dict)
            except (ValueError, ValidationError, json.JSONDecodeError) as exc:
                last_error = exc
                logger.warning(
                    "Gemini JSON validation failed on attempt %d (%s): %s",
                    attempt + 1,
                    active_model,
                    str(exc),
                )
                current_prompt = (
                    f"{prompt}\n\n"
                    "IMPORTANT CORRECTION: Your previous output failed JSON schema validation "
                    f"with error: {str(exc)[:400]}. "
                    "Return strictly valid JSON matching every required field and constraint."
                )
            except genai_errors.APIError as exc:
                last_error = exc
                status_code = getattr(exc, "code", None)
                logger.warning(
                    "Gemini APIError on attempt %d (%s, status=%s): %s",
                    attempt + 1,
                    active_model,
                    status_code,
                    getattr(exc, "message", str(exc)),
                )
                if status_code in (429, 500, 503, 504) and attempt < max_retries:
                    model_idx += 1
                    continue
                if status_code in (401, 403):
                    raise AIServiceError(
                        "Gemini API authentication failed. Please verify GEMINI_API_KEY on the server."
                    ) from exc
                if status_code == 429:
                    raise AIServiceError(
                        "Gemini API rate limit reached. Please wait a moment and try again."
                    ) from exc
                if status_code in (500, 503, 504):
                    raise AIServiceError(
                        "Gemini AI is experiencing temporary high demand. Please try again in a few seconds."
                    ) from exc
                raise AIServiceError(
                    "The AI career engine could not complete your request right now. "
                    "Please verify your Gemini API configuration or try again shortly."
                ) from exc
            except Exception as exc:
                logger.exception("Unexpected Gemini SDK failure")
                raise AIServiceError(
                    "The AI career engine could not complete your request right now. "
                    "Please verify your Gemini API configuration or try again shortly."
                ) from exc

        logger.error("Gemini failed schema validation after retries: %s", last_error)
        raise AIServiceError(
            "The AI generated an incomplete roadmap format. Please try generating again."
        )

    def generate_roadmap(
        self,
        profile: StudentProfile,
        career_path: CareerPath,
    ) -> GeminiRoadmapSchema:
        """Generate a personalized semester-wise career roadmap for the student."""
        prompt = f"""Generate a comprehensive, personalized B.Tech career roadmap in JSON.

Student Profile:
{_format_profile_context(profile)}

Target Career Path:
- Title: {career_path.title}
- Category: {career_path.category}
- Description: {career_path.description}
- Core Skills Preview: {", ".join(career_path.required_skills)}

Requirements:
1. Build the `roadmap` array covering from Semester {profile.semester} through Semester 8 (at least 1 stage per remaining semester, or focused stages if Semester 7/8). Each stage must have unique milestone IDs like "sem{profile.semester}-ms1".
2. Include at least 5 `projects` progressing from Beginner to Intermediate to Advanced, all directly relevant to {career_path.title}.
3. Include detailed `skills` with `priority` ("High" | "Medium" | "Low"), `topics`, `prerequisites`, `estimated_duration`, `practical_exercises`, and `evaluation_criteria`.
4. Build a realistic `weekly_plan` totaling roughly {profile.weekly_learning_hours} hours/week covering learning, practice, projects, revision, and assessment.
5. Include trustworthy `resources` distinguishing `Free`, `Paid`, and `Freemium`, without fabricating URLs (set `url` to null if unsure).
6. Include actionable `internship_preparation` and `common_mistakes`.
"""
        result = self._generate_structured(prompt, GeminiRoadmapSchema, temperature=0.35)
        return _normalize_roadmap_milestones(result)

    def modify_roadmap(
        self,
        profile: StudentProfile,
        career_path: CareerPath,
        existing_roadmap_json: dict,
        modification_request: str,
    ) -> GeminiRoadmapSchema:
        """Revise an existing career roadmap based on the student's change request."""
        compact_existing = {
            "career_title": existing_roadmap_json.get("career_title"),
            "recommended_primary_language": existing_roadmap_json.get(
                "recommended_primary_language"
            ),
            "semesters": [
                {"semester": s.get("semester"), "title": s.get("title")}
                for s in existing_roadmap_json.get("roadmap", [])
            ],
            "skills": [s.get("name") for s in existing_roadmap_json.get("skills", [])],
        }
        prompt = f"""Revise the student's existing career roadmap based on their modification request while keeping full schema completeness.

Student Profile:
{_format_profile_context(profile)}

Target Career Path: {career_path.title} ({career_path.category})

Existing Roadmap Summary:
{json.dumps(compact_existing, indent=2)}

Student Modification Request:
"{modification_request}"

Generate the complete updated roadmap JSON reflecting this change accurately across primary language, semester stages, skills, at least 5 projects, resources, internship prep, common mistakes, and weekly plan.
"""
        result = self._generate_structured(prompt, GeminiRoadmapSchema, temperature=0.35)
        return _normalize_roadmap_milestones(result)

    def compare_careers(
        self,
        profile: StudentProfile,
        career_a: CareerPath,
        career_b: CareerPath,
    ) -> CareerComparisonSchema:
        """Compare two career paths tailored to the student's background."""
        prompt = f"""Compare these two B.Tech career paths objectively for this specific student.
Do NOT declare one career universally better; explain trade-offs and fit based on the student's branch, semester, experience, and interests.

Student Profile:
{_format_profile_context(profile)}

Option A: {career_a.title} ({career_a.category}) — {career_a.description}
Option B: {career_b.title} ({career_b.category}) — {career_b.description}

Provide a structured JSON comparison covering required skills, learning sequence for each, project requirements, relevant B.Tech subjects, career suitability for this student, and preparation differences.
"""
        return self._generate_structured(prompt, CareerComparisonSchema, temperature=0.35)

    def answer_career_doubt(
        self,
        profile: StudentProfile,
        active_roadmap_json: dict | None,
        history: list[ChatHistory],
        user_message: str,
    ) -> ChatReplySchema:
        """Answer a student's educational or career question using saved profile and roadmap context."""
        roadmap_summary = None
        if active_roadmap_json:
            roadmap_summary = {
                "career_title": active_roadmap_json.get("career_title"),
                "recommended_primary_language": active_roadmap_json.get(
                    "recommended_primary_language"
                ),
                "estimated_preparation_timeline": active_roadmap_json.get(
                    "estimated_preparation_timeline"
                ),
                "skills": [s.get("name") for s in active_roadmap_json.get("skills", [])[:8]],
                "next_steps": active_roadmap_json.get("next_steps", [])[:4],
            }

        recent_history = [
            {"role": item.role, "message": item.message} for item in history[-10:]
        ]

        prompt = f"""You are mentoring this B.Tech student in a career doubt chat.
Focus strictly on practical educational, skill-building, project, internship, or exam-preparation guidance tailored to their profile.
If the user asks an unrelated non-career question, politely steer back to their engineering and career journey.

Student Profile:
{_format_profile_context(profile)}

Active Roadmap Context:
{json.dumps(roadmap_summary, indent=2) if roadmap_summary else "No roadmap generated yet."}

Recent Conversation:
{json.dumps(recent_history, indent=2)}

Student's New Question:
"{user_message}"

Return JSON with `reply` (clear, structured, actionable markdown-friendly text) and `suggested_followups` (2-3 helpful follow-up questions).
"""
        return self._generate_structured(prompt, ChatReplySchema, temperature=0.45)


_cached_service: tuple[tuple[str, str], GeminiService] | None = None


def get_gemini_service() -> GeminiService:
    """Return a cached GeminiService instance for dependency injection (easy to mock in pytest)."""
    global _cached_service
    try:
        settings = get_settings()
        cache_key = (settings.require_gemini_api_key(), settings.gemini_model)
        if _cached_service is not None and _cached_service[0] == cache_key:
            return _cached_service[1]
        service = GeminiService()
        _cached_service = (cache_key, service)
        return service
    except ConfigurationError:
        raise
    except Exception as exc:
        logger.exception("Failed to initialize GeminiService")
        raise AIServiceError(
            "AI service could not be initialized. Check server configuration."
        ) from exc

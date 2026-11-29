"""Gemini API adapter with bounded response parsing and useful errors."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from google import genai

from prompts import SYSTEM_INSTRUCTION, build_prompt


class GeminiAnalysisError(RuntimeError):
    """Raised when Gemini is unavailable or returns unusable output."""


def _normalize(payload: dict[str, Any]) -> dict[str, Any]:
    list_fields = (
        "extracted_skills", "technical_skills", "missing_skills", "strengths", "weaknesses",
        "improvement_suggestions", "relevant_job_roles", "learning_roadmap", "missing_technologies",
        "gap_analysis", "recommended_courses",
    )
    for field in list_fields:
        value = payload.get(field, [])
        payload[field] = value if isinstance(value, list) else []
    for field in ("ats_score", "match_percentage"):
        value = payload.get(field)
        if field == "match_percentage" and value is None:
            continue
        try:
            payload[field] = max(0, min(100, int(float(value))))
        except (TypeError, ValueError):
            payload[field] = 0 if field == "ats_score" else None
    payload["ats_rationale"] = str(payload.get("ats_rationale", ""))
    return payload


def analyze(context: list[dict[str, str]], job_description: str | None, api_key: str | None = None) -> dict[str, Any]:
    """Ask Gemini for the structured report. API keys are read only from config/env."""
    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key:
        raise GeminiAnalysisError("Set GEMINI_API_KEY in your .env file or Streamlit secrets to run analysis.")
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    try:
        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model=model,
            contents=build_prompt(context, job_description),
            config={"system_instruction": SYSTEM_INSTRUCTION, "response_mime_type": "application/json", "temperature": 0.2},
        )
        raw = response.text or ""
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ValueError("Expected a JSON object")
        return _normalize(result)
    except GeminiAnalysisError:
        raise
    except Exception as exc:
        raise GeminiAnalysisError("Gemini analysis failed. Check your API key, model access, and network, then try again.") from exc

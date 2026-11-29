"""System and user prompt construction for evidence-grounded resume analysis."""

import json


OUTPUT_SCHEMA = {
    "extracted_skills": ["skill"],
    "technical_skills": ["technical skill"],
    "missing_skills": ["skill from job description not evidenced in resume"],
    "ats_score": 0,
    "ats_rationale": "short evidence-based rationale",
    "strengths": ["strength"],
    "weaknesses": ["weakness"],
    "improvement_suggestions": ["actionable suggestion"],
    "relevant_job_roles": ["role"],
    "learning_roadmap": [{"step": "topic", "detail": "what to learn and why"}],
    "match_percentage": 0,
    "missing_technologies": ["technology"],
    "gap_analysis": ["gap and evidence"],
    "recommended_courses": ["course or topic recommendation"],
}

SYSTEM_INSTRUCTION = """You are a careful resume coach. Use only the resume evidence and job description provided. Never invent credentials, skills, achievements, or experience. ATS score is an approximate resume quality/readability score out of 100, not a hiring probability. When no job description is provided, leave match_percentage as null and make missing_skills empty. Return only valid JSON matching the requested schema. Keep lists concise, specific, and actionable. Distinguish a skill not mentioned from a skill the candidate does not have."""


def build_prompt(resume_context: list[dict[str, str]], job_description: str | None) -> str:
    context = "\n\n".join(f"[{item['section']}] {item['text']}" for item in resume_context)
    return f"""Analyze this resume context. Compare it with the job description only when one is provided.

RESUME CONTEXT (retrieved semantically from the uploaded resume):
{context}

JOB DESCRIPTION:
{job_description or "No job description provided."}

Return a JSON object with exactly these fields and types. Use numeric scores from 0 to 100, null for match_percentage when there is no job description, and arrays for list fields:
{json.dumps(OUTPUT_SCHEMA, indent=2)}

Keep advice grounded in the supplied text. For missing skills, describe items as not evidenced in the resume rather than asserting the candidate lacks them."""

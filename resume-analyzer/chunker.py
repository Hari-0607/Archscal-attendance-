"""Split resume text into section-aware, retrieval-friendly chunks."""

from __future__ import annotations

import re

SECTION_PATTERNS: dict[str, tuple[str, ...]] = {
    "Education": ("education", "academic background", "academics"),
    "Skills": ("skills", "technical skills", "core competencies", "technologies"),
    "Projects": ("projects", "personal projects", "selected projects"),
    "Experience": ("experience", "employment", "work history", "professional experience"),
    "Certifications": ("certifications", "certificates", "licenses"),
}
ALL_SECTIONS = (*SECTION_PATTERNS.keys(), "Other")


def _section_for_heading(line: str) -> str | None:
    normalized = re.sub(r"[^a-z ]", " ", line.lower()).strip()
    normalized = re.sub(r"\s+", " ", normalized)
    for section, aliases in SECTION_PATTERNS.items():
        if normalized in aliases or any(normalized.startswith(alias + " ") for alias in aliases):
            return section
    return None


def chunk_resume(text: str, max_chars: int = 1400) -> list[dict[str, str]]:
    """Group content under recognized headings and split oversized sections."""
    if max_chars < 200:
        raise ValueError("max_chars must be at least 200")
    sections: list[tuple[str, list[str]]] = []
    current = "Other"
    body: list[str] = []
    for line in text.splitlines():
        section = _section_for_heading(line.strip().rstrip(":"))
        if section:
            if body:
                sections.append((current, body))
            current, body = section, []
        elif line.strip():
            body.append(line.strip())
    if body:
        sections.append((current, body))
    if not sections:
        sections = [("Other", [text.strip()])]

    chunks: list[dict[str, str]] = []
    for section, lines in sections:
        buffer = f"{section}: "
        for line in lines:
            if len(buffer) > len(section) + 2 and len(buffer) + len(line) + 1 > max_chars:
                chunks.append({"section": section, "text": buffer.strip()})
                buffer = f"{section}: "
            buffer += line + "\n"
        if buffer.strip() != f"{section}:":
            chunks.append({"section": section, "text": buffer.strip()})
    return chunks

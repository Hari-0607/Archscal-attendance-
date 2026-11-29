"""Report formatting, environment setup, and small presentation helpers."""

from __future__ import annotations

import os
from io import BytesIO
from typing import Any

from dotenv import load_dotenv
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def load_config() -> None:
    """Load a local .env file without overwriting environment variables."""
    load_dotenv(override=False)


def gemini_key() -> str | None:
    """Read an optional Streamlit secret or environment variable."""
    try:
        import streamlit as st

        return st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
    except Exception:
        return os.getenv("GEMINI_API_KEY")


def create_report_pdf(result: dict[str, Any], resume_name: str) -> bytes:
    """Render an analysis dictionary to a compact downloadable PDF."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=0.65 * inch, leftMargin=0.65 * inch)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER, textColor=colors.HexColor("#4338ca")))
    story = [Paragraph("Resume Analysis Report", styles["ReportTitle"]), Paragraph(resume_name, styles["Normal"]), Spacer(1, 16)]
    ats = result.get("ats_score", 0)
    match = result.get("match_percentage")
    score_data = [["ATS score", f"{ats}/100", "Job match", f"{match}%" if match is not None else "Not provided"]]
    score_table = Table(score_data, colWidths=[1.25 * inch, 1.2 * inch, 1.25 * inch, 1.4 * inch])
    score_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eef2ff")), ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#312e81")), ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#c7d2fe")), ("PADDING", (0, 0), (-1, -1), 9)]))
    story.extend([score_table, Spacer(1, 14)])
    sections = [
        ("ATS rationale", result.get("ats_rationale")), ("Extracted skills", result.get("extracted_skills")),
        ("Technical skills", result.get("technical_skills")), ("Missing skills", result.get("missing_skills")),
        ("Strengths", result.get("strengths")), ("Weaknesses", result.get("weaknesses")),
        ("Improvement suggestions", result.get("improvement_suggestions")), ("Relevant job roles", result.get("relevant_job_roles")),
        ("Learning roadmap", result.get("learning_roadmap")), ("Missing technologies", result.get("missing_technologies")),
        ("Gap analysis", result.get("gap_analysis")), ("Recommended courses", result.get("recommended_courses")),
    ]
    for title, value in sections:
        if not value:
            continue
        story.append(Paragraph(title, styles["Heading2"]))
        values = value if isinstance(value, list) else [value]
        for item in values:
            if isinstance(item, dict):
                line = f"{item.get('step', '')}: {item.get('detail', '')}"
            else:
                line = str(item)
            safe = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(f"• {safe}", styles["BodyText"]))
            story.append(Spacer(1, 3))
    story.extend([Spacer(1, 18), Paragraph("AI-generated guidance; verify details before using this report.", styles["Italic"])])
    doc.build(story)
    return buffer.getvalue()

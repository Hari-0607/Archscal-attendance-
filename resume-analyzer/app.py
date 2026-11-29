"""Resume analysis dashboard. Run with: streamlit run app.py"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

import streamlit as st

from chunker import ALL_SECTIONS, chunk_resume
from gemini_service import GeminiAnalysisError, analyze
from parser import DocumentParseError, extract_text
from retriever import retrieve
from utils import create_report_pdf, gemini_key, load_config
from vector_store import ResumeVectorStore

load_config()

st.set_page_config(page_title="ResumeIQ · AI Resume Analyzer", page_icon="✦", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#172033; --muted:#667085; --line:#e8eaf1; --brand:#6257e8; --soft:#f7f7fb; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--ink); }
.stApp { background:linear-gradient(150deg,#f7f8ff 0%,#fafbfc 32%,#fff 80%); }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.035em; }
.hero { padding:1.4rem 0 .8rem; }
.eyebrow { color:var(--brand); text-transform:uppercase; letter-spacing:.13em; font-size:.73rem; font-weight:700; }
.hero h1 { font-size:2.8rem; margin:.2rem 0; }
.hero p { color:var(--muted); font-size:1.03rem; }
.card { background:white; border:1px solid var(--line); border-radius:18px; padding:1.2rem 1.3rem; box-shadow:0 6px 24px #1a20400a; height:100%; }
.score { font-family:'Manrope'; font-size:2.8rem; font-weight:800; color:var(--brand); line-height:1.1; }
.score-label { color:var(--muted); font-size:.9rem; }
.tag { display:inline-block; background:#f0efff; color:#4338ca; border-radius:999px; padding:.32rem .68rem; margin:.2rem .25rem .2rem 0; font-size:.82rem; }
.muted { color:var(--muted); }
div.stButton > button[kind="primary"] { background:var(--brand); border:0; border-radius:10px; font-weight:700; padding:.65rem 1rem; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><div class="eyebrow">Career intelligence · RAG powered</div><h1>ResumeIQ</h1><p>Understand your resume. Find your next opportunity.</p></div>', unsafe_allow_html=True)

# Fictional report to preview dashboard sections before configuring Gemini.
DEMO_RESULT: dict[str, Any] = {
    "ats_score": 78,
    "ats_rationale": "Clear technical experience and relevant keywords. Add measurable outcomes and detail about deployment and monitoring.",
    "match_percentage": 74,
    "extracted_skills": ["Python", "React", "TypeScript", "SQL", "FastAPI", "PostgreSQL", "Docker", "REST APIs"],
    "technical_skills": ["Python", "React", "TypeScript", "FastAPI", "PostgreSQL", "Docker", "AWS"],
    "missing_skills": ["CI/CD", "Monitoring", "Distributed systems"],
    "strengths": ["Relevant full-stack experience across React and Python APIs.", "Evidence of testing, query optimization, and accessibility work."],
    "weaknesses": ["Most achievements lack specific impact measures.", "Cloud and production monitoring experience is not clearly described."],
    "improvement_suggestions": ["Add safe, verifiable metrics to experience bullets.", "Describe deployment, monitoring, and CI/CD work if you have done it."],
    "relevant_job_roles": ["Software Engineer", "Full-stack Engineer", "Python Backend Engineer"],
    "learning_roadmap": [
        {"step": "CI/CD fundamentals", "detail": "Practice building and deploying a test pipeline for a small API."},
        {"step": "Production observability", "detail": "Learn logs, metrics, traces, and service-level indicators."},
    ],
    "missing_technologies": ["CI/CD tooling", "Monitoring platform"],
    "gap_analysis": ["The role asks for deployment reliability; the resume mentions Docker but gives limited evidence of production releases."],
    "recommended_courses": ["A hands-on CI/CD course using GitHub Actions", "Introductory observability and monitoring labs"],
}

with st.sidebar:
    st.markdown("## ✦ ResumeIQ")
    st.caption("Private, evidence-grounded resume coaching")
    st.markdown("---")
    st.markdown("**How analysis works**")
    st.caption("Your document is split into sections, embedded locally, and relevant passages are retrieved before Gemini prepares feedback.")
    st.info("Uploads are processed for this session and stored locally in ChromaDB. Avoid uploading documents you are not authorized to process.")
    if not gemini_key():
        st.warning("Add GEMINI_API_KEY to .env to enable analysis.")

left, right = st.columns([1, 1], gap="large")
with left:
    st.markdown("### 01 · Your resume")
    resume_file = st.file_uploader("Upload resume", type=["pdf", "docx", "txt"], help="PDF, DOCX, or TXT · text-based PDFs work best", key="resume_upload")
with right:
    st.markdown("### 02 · Target role (optional)")
    jd_file = st.file_uploader("Upload job description", type=["pdf", "docx", "txt"], help="Add a job description for match scoring and gap analysis", key="jd_upload")

sample_resume = Path(__file__).parent / "sample_data" / "sample_resume.txt"
sample_job = Path(__file__).parent / "sample_data" / "sample_job_description.txt"
demo_col, download_col = st.columns([1, 2])
with demo_col:
    if st.button("Preview dashboard with fictional sample"):
        st.session_state["analysis"] = DEMO_RESULT
        st.session_state["resume_name"] = "Jordan Lee · fictional sample"
        st.session_state["sections"] = ["Education", "Skills", "Experience", "Projects", "Certifications"]
        st.session_state["is_demo"] = True
with download_col:
    st.download_button("Download sample resume", data=sample_resume.read_bytes(), file_name="sample_resume.txt", mime="text/plain")
    st.download_button("Download sample job description", data=sample_job.read_bytes(), file_name="sample_job_description.txt", mime="text/plain")

analyze_clicked = st.button("✦  Analyze my resume", type="primary", use_container_width=True, disabled=resume_file is None)
if analyze_clicked:
    try:
        resume_bytes = resume_file.getvalue()
        resume_hash = hashlib.sha256(resume_bytes).hexdigest()[:20]
        with st.status("Building your evidence-grounded analysis…", expanded=True) as status:
            st.write("Reading resume text")
            resume_text = extract_text(resume_bytes, resume_file.name)
            chunks = chunk_resume(resume_text)
            if not chunks:
                raise DocumentParseError("No resume content could be divided into sections.")
            st.write(f"Found {len(chunks)} resume chunks")
            st.write("Creating local embeddings and indexing in ChromaDB")
            store = ResumeVectorStore(os.getenv("CHROMA_DB_PATH", "chroma_db"))
            collection = store.index(chunks, resume_hash)
            jd_text: str | None = extract_text(jd_file.getvalue(), jd_file.name) if jd_file else None
            query = f"Resume skills education projects experience certifications. Target job description: {jd_text}" if jd_text else "Resume skills, education, projects, experience, certifications, accomplishments, and career strengths"
            context = retrieve(collection, query, k=min(8, len(chunks)))
            if not context:
                raise RuntimeError("Could not retrieve resume context. Please try a different document.")
            st.write("Asking Gemini to assess retrieved evidence")
            result = analyze(context, jd_text, gemini_key())
            st.session_state["analysis"] = result
            st.session_state["resume_name"] = resume_file.name
            st.session_state["is_demo"] = False
            st.session_state["sections"] = sorted({item["section"] for item in chunks}, key=lambda name: ALL_SECTIONS.index(name) if name in ALL_SECTIONS else len(ALL_SECTIONS))
            status.update(label="Analysis ready", state="complete", expanded=False)
    except (DocumentParseError, GeminiAnalysisError, RuntimeError, ValueError) as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Analysis could not be completed: {exc}")

result: dict[str, Any] | None = st.session_state.get("analysis")
if result:
    st.markdown("---")
    st.markdown("### Your analysis")
    if st.session_state.get("is_demo"):
        st.info("Fictional sample preview. This report is illustrative and was not generated by Gemini or retrieved from a resume.")
    a, b, c = st.columns([1, 1, 2], gap="medium")
    with a:
        st.markdown(f'<div class="card"><div class="score">{result.get("ats_score", 0)}<span style="font-size:1rem">/100</span></div><div class="score-label">ATS readiness score</div></div>', unsafe_allow_html=True)
    with b:
        match = result.get("match_percentage")
        match_text = f'{match}%' if match is not None else "—"
        st.markdown(f'<div class="card"><div class="score">{match_text}</div><div class="score-label">Job description match</div></div>', unsafe_allow_html=True)
    with c:
        st.markdown(f'<div class="card"><b>Score context</b><p class="muted">{result.get("ats_rationale", "An approximate resume quality score, not a hiring prediction.")}</p><span class="muted">Sections found: {", ".join(st.session_state.get("sections", []))}</span></div>', unsafe_allow_html=True)

    tab_overview, tab_skills, tab_roles, tab_job = st.tabs(["Overview", "Skills", "Roles & roadmap", "Job fit"])
    with tab_overview:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### ✨ Strengths")
            for item in result.get("strengths", []):
                st.success(item, icon="✓")
            st.markdown("#### 🛠 Improvements")
            for item in result.get("improvement_suggestions", []):
                st.markdown(f"- {item}")
        with col2:
            st.markdown("#### Areas to strengthen")
            for item in result.get("weaknesses", []):
                st.warning(item, icon="↗")
            st.markdown("#### Resume sections detected")
            st.write(" · ".join(st.session_state.get("sections", [])) or "Other")
    with tab_skills:
        skill_col, tech_col = st.columns(2)
        with skill_col:
            st.markdown("#### Extracted skills")
            for item in result.get("extracted_skills", []):
                st.markdown(f'<span class="tag">{item}</span>', unsafe_allow_html=True)
        with tech_col:
            st.markdown("#### Technical skills")
            for item in result.get("technical_skills", []):
                st.markdown(f'<span class="tag">{item}</span>', unsafe_allow_html=True)
        missing = result.get("missing_skills", [])
        if missing:
            st.markdown("#### Not evidenced for this job")
            st.caption("These skills appear in the job description but were not found in the retrieved resume evidence.")
            st.write(" · ".join(missing))
    with tab_roles:
        st.markdown("#### Roles aligned with your experience")
        st.write(" · ".join(result.get("relevant_job_roles", [])) or "No roles returned")
        st.markdown("#### Learning roadmap")
        for index, item in enumerate(result.get("learning_roadmap", []), start=1):
            if isinstance(item, dict):
                st.markdown(f"**{index}. {item.get('step', 'Next step')}**  \n{item.get('detail', '')}")
            else:
                st.markdown(f"**{index}.** {item}")
    with tab_job:
        if result.get("match_percentage") is None:
            st.info("Upload a job description on your next analysis to get a role match, technology gaps, and course suggestions.")
        else:
            st.markdown("#### Missing technologies")
            st.write(" · ".join(result.get("missing_technologies", [])) or "No major missing technologies were identified.")
            st.markdown("#### Gap analysis")
            for item in result.get("gap_analysis", []):
                st.markdown(f"- {item}")
            st.markdown("#### Recommended courses and topics")
            for item in result.get("recommended_courses", []):
                st.markdown(f"- {item}")
    pdf = create_report_pdf(result, st.session_state.get("resume_name", "Resume"))
    st.download_button("Download analysis as PDF", data=pdf, file_name="resume-analysis.pdf", mime="application/pdf")
else:
    st.markdown("---")
    card_a, card_b, card_c = st.columns(3)
    card_a.markdown('<div class="card"><b>✦ Evidence first</b><p class="muted">Feedback grounded in passages retrieved from your resume.</p></div>', unsafe_allow_html=True)
    card_b.markdown('<div class="card"><b>◈ Job-aware</b><p class="muted">Compare against a target role to uncover gaps that matter.</p></div>', unsafe_allow_html=True)
    card_c.markdown('<div class="card"><b>↗ Actionable</b><p class="muted">Get focused suggestions, roles, and a learning roadmap.</p></div>', unsafe_allow_html=True)

st.caption("ResumeIQ provides AI-generated coaching, not hiring advice. Scores are estimates and should be reviewed alongside your own judgment.")

# ResumeIQ · AI Resume Analyzer

A standalone Streamlit resume coach. It extracts text from PDF, DOCX, or TXT files, splits the resume into logical sections, indexes sections with Sentence Transformers and ChromaDB, retrieves evidence semantically, and asks Google Gemini for a structured analysis. An optional job description adds match scoring and gap analysis. Reports can be downloaded as PDF.

## Requirements

- Python 3.10–3.12
- A Google Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)
- Internet access on first launch to download the embedding model and call Gemini

## Setup

From this directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY` to your key. You can optionally set `GEMINI_MODEL` (defaults to `gemini-2.5-flash`) and `CHROMA_DB_PATH` (defaults to `chroma_db`). Start the app:

```powershell
streamlit run app.py
```

Then open the local URL printed by Streamlit. On macOS/Linux, create the environment with `python3 -m venv .venv` and activate it with `source .venv/bin/activate`.

To preview the dashboard without an API key, click **Preview dashboard with fictional sample**. The sample report is illustrative and does not call Gemini. For a real RAG ingestion, upload the included `sample_data/sample_resume.txt` and `sample_data/sample_job_description.txt`, set your own Gemini API key, and click **Analyze my resume**.

## Deploy

Deploy this directory as a Streamlit Community Cloud app with `app.py` as the entry point. Add `GEMINI_API_KEY` and optionally `GEMINI_MODEL` under app secrets. Do not commit `.env` or the local `chroma_db/`; each uploaded resume is re-embedded when analyzed. Persistent Chroma storage is local to the running app instance.

## Modules

- `app.py` — Streamlit dashboard and orchestration
- `parser.py` — PDF, DOCX, and text extraction with parse errors
- `chunker.py` — section-aware chunking for Education, Skills, Projects, Experience, Certifications, and Other
- `embeddings.py` — lazy Sentence Transformers model loading
- `vector_store.py` — local persistent ChromaDB collections
- `retriever.py` — semantic retrieval of relevant resume passages
- `gemini_service.py`, `prompts.py` — Gemini JSON analysis and validation
- `utils.py` — environment config and PDF report creation

## Privacy and limitations

Resume content is embedded locally and sent to Gemini for analysis. The app does not retain source files; Chroma stores derived text chunks locally so they can be retrieved during analysis. Delete `chroma_db/` to remove indexed content. Scanned image-only PDFs are not OCR'd. Scores are heuristic coaching estimates and are not predictions of hiring outcomes.

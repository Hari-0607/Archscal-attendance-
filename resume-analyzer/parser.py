"""Document text extraction for uploaded resumes and job descriptions."""

from __future__ import annotations

from io import BytesIO

import pdfplumber
from docx import Document


class DocumentParseError(ValueError):
    """Raised when a document cannot be read or contains no usable text."""


def extract_text(data: bytes, filename: str) -> str:
    """Extract text from PDF, DOCX, or plain-text uploads."""
    if not data:
        raise DocumentParseError("The uploaded file is empty.")
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    try:
        if suffix == "pdf":
            with pdfplumber.open(BytesIO(data)) as pdf:
                text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        elif suffix == "docx":
            doc = Document(BytesIO(data))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                parts.extend(" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows)
            text = "\n".join(parts)
        elif suffix in {"txt", "md"}:
            text = data.decode("utf-8-sig")
        else:
            raise DocumentParseError("Unsupported file type. Upload a PDF, DOCX, or TXT file.")
    except DocumentParseError:
        raise
    except Exception as exc:
        raise DocumentParseError(f"Could not read {filename}. Check that it is a valid, text-based document.") from exc
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if not text:
        raise DocumentParseError("No readable text was found. Scanned PDFs need OCR before upload.")
    return text

"""Small ChromaDB persistence wrapper for one resume analysis at a time."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import uuid4

import chromadb

from embeddings import embed_texts


def _safe_collection_name(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]", "-", text.lower()).strip("-_")[:24]
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
    return f"resume-{slug or 'upload'}-{digest}"


class ResumeVectorStore:
    """Store and query chunks in a local, persistent Chroma collection."""

    def __init__(self, persist_directory: str = "chroma_db") -> None:
        Path(persist_directory).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=persist_directory)

    def index(self, chunks: list[dict[str, str]], key: str):
        """Replace the collection for this resume and return its handle."""
        name = _safe_collection_name(key)
        try:
            self.client.delete_collection(name)
        except Exception:
            pass
        collection = self.client.create_collection(name=name, metadata={"hnsw:space": "cosine"})
        collection.add(
            ids=[str(uuid4()) for _ in chunks],
            documents=[item["text"] for item in chunks],
            metadatas=[{"section": item["section"]} for item in chunks],
            embeddings=embed_texts([item["text"] for item in chunks]),
        )
        return collection

    def clear(self, key: str) -> None:
        """Delete a resume's persisted collection when requested."""
        try:
            self.client.delete_collection(_safe_collection_name(key))
        except Exception:
            pass

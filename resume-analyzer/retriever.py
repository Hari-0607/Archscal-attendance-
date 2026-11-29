"""Semantic retrieval helpers for resume context."""

from __future__ import annotations

from embeddings import embed_texts


def retrieve(collection, query: str, k: int = 8) -> list[dict[str, str]]:
    """Return the most relevant stored resume chunks for a query."""
    result = collection.query(query_embeddings=embed_texts([query]), n_results=k, include=["documents", "metadatas", "distances"])
    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]
    return [
        {"text": document, "section": metadata.get("section", "Other"), "distance": str(distance)}
        for document, metadata, distance in zip(documents, metadatas, distances)
    ]

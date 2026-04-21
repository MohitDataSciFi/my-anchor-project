"""
Anchor — RAG Service
Chunking, embedding (Gemini), and vector search via Pinecone.
"""

from __future__ import annotations

import hashlib
import logging
from typing import Optional

import httpx

from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


# ── Embedding ────────────────────────────────────────────────

async def embed_text(text: str) -> list[float]:
    """Generate embeddings using Gemini's text-embedding-004 model."""
    keys = settings.get_keys("gemini")
    if not keys:
        raise RuntimeError("No Gemini API keys configured for embeddings")

    key = keys[0]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={key}"

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(url, json={
            "model": "models/text-embedding-004",
            "content": {"parts": [{"text": text}]},
        })
        resp.raise_for_status()
        data = resp.json()

    return data["embedding"]["values"]


# ── Chunking ─────────────────────────────────────────────────

def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100,
) -> list[str]:
    """Split text into overlapping chunks for embedding."""
    if not text:
        return []

    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap

    return chunks


# ── Pinecone Client ──────────────────────────────────────────

class PineconeClient:
    """Async Pinecone REST client (no SDK dependency)."""

    def __init__(self):
        keys = settings.get_keys("pinecone")
        if not keys:
            raise RuntimeError("No Pinecone API keys configured")
        self.api_key = keys[0]
        self.env = settings.PINECONE_ENV
        self._host_cache: dict[str, str] = {}

    async def _get_host(self, index_name: str) -> str:
        """Get the host URL for a Pinecone index."""
        if index_name in self._host_cache:
            return self._host_cache[index_name]

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"https://api.pinecone.io/indexes/{index_name}",
                headers={"Api-Key": self.api_key},
            )
            resp.raise_for_status()
            host = resp.json()["host"]
            self._host_cache[index_name] = host
            return host

    async def upsert(
        self,
        index_name: str,
        vectors: list[dict],
        namespace: str = "",
    ) -> dict:
        """Upsert vectors to a Pinecone index."""
        host = await self._get_host(index_name)

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"https://{host}/vectors/upsert",
                headers={"Api-Key": self.api_key},
                json={"vectors": vectors, "namespace": namespace},
            )
            resp.raise_for_status()
            return resp.json()

    async def query(
        self,
        index_name: str,
        vector: list[float],
        top_k: int = 5,
        namespace: str = "",
        filter: dict | None = None,
        include_metadata: bool = True,
    ) -> list[dict]:
        """Query a Pinecone index for similar vectors."""
        host = await self._get_host(index_name)

        body: dict = {
            "vector": vector,
            "topK": top_k,
            "namespace": namespace,
            "includeMetadata": include_metadata,
        }
        if filter:
            body["filter"] = filter

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"https://{host}/query",
                headers={"Api-Key": self.api_key},
                json=body,
            )
            resp.raise_for_status()
            return resp.json().get("matches", [])

    async def delete(
        self,
        index_name: str,
        ids: list[str] | None = None,
        namespace: str = "",
        filter: dict | None = None,
    ) -> dict:
        """Delete vectors from a Pinecone index."""
        host = await self._get_host(index_name)

        body: dict = {"namespace": namespace}
        if ids:
            body["ids"] = ids
        if filter:
            body["filter"] = filter

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"https://{host}/vectors/delete",
                headers={"Api-Key": self.api_key},
                json=body,
            )
            resp.raise_for_status()
            return resp.json()


# ── Singleton ────────────────────────────────────────────────

_pinecone: PineconeClient | None = None


def get_pinecone() -> PineconeClient:
    global _pinecone
    if _pinecone is None:
        _pinecone = PineconeClient()
    return _pinecone


# ── High-Level RAG Functions ─────────────────────────────────

INDEX_NAME = "anchor-notes"


async def index_document(
    doc_id: str,
    text: str,
    metadata: dict,
    user_id: str,
) -> int:
    """
    Chunk a document, embed each chunk, and upsert to Pinecone.
    Returns the number of chunks indexed.
    """
    chunks = chunk_text(text)
    if not chunks:
        return 0

    pc = get_pinecone()
    vectors = []

    for i, chunk in enumerate(chunks):
        embedding = await embed_text(chunk)
        chunk_id = f"{doc_id}_chunk_{i}"
        vectors.append({
            "id": chunk_id,
            "values": embedding,
            "metadata": {
                **metadata,
                "user_id": user_id,
                "chunk_index": i,
                "text": chunk[:1000],  # Store text in metadata for retrieval
            },
        })

    await pc.upsert(INDEX_NAME, vectors, namespace=user_id)
    logger.info(f"Indexed {len(vectors)} chunks for doc {doc_id}")
    return len(vectors)


async def search_similar(
    query: str,
    user_id: str,
    top_k: int = 5,
    filter: dict | None = None,
) -> list[dict]:
    """
    Embed a query and search Pinecone for similar documents.
    Returns matches with metadata.
    """
    query_embedding = await embed_text(query)
    pc = get_pinecone()

    matches = await pc.query(
        INDEX_NAME,
        vector=query_embedding,
        top_k=top_k,
        namespace=user_id,
        filter=filter,
    )

    return [
        {
            "id": m["id"],
            "score": m["score"],
            "text": m.get("metadata", {}).get("text", ""),
            "metadata": m.get("metadata", {}),
        }
        for m in matches
    ]


async def delete_document(doc_id: str, user_id: str) -> None:
    """Delete all chunks for a document from Pinecone."""
    pc = get_pinecone()
    # Delete by prefix filter — Pinecone supports id prefix
    await pc.delete(
        INDEX_NAME,
        filter={"doc_id": {"$eq": doc_id}},
        namespace=user_id,
    )
    logger.info(f"Deleted all chunks for doc {doc_id}")


async def hybrid_search(
    query: str,
    user_id: str,
    db=None,
    top_k: int = 10,
    filter: dict | None = None,
) -> list[dict]:
    """
    Hybrid search: combines vector similarity (Pinecone) with keyword
    matching (PostgreSQL ILIKE). Results are merged and re-ranked by
    a weighted score: 0.7 * vector_score + 0.3 * keyword_boost.
    """
    results_map: dict[str, dict] = {}

    # 1. Vector search via Pinecone
    try:
        vector_results = await search_similar(query, user_id, top_k=top_k, filter=filter)
        for r in vector_results:
            doc_id = r["metadata"].get("doc_id", r["id"])
            results_map[doc_id] = {
                "id": r["id"],
                "text": r["text"],
                "metadata": r["metadata"],
                "vector_score": r["score"],
                "keyword_score": 0.0,
            }
    except Exception as e:
        logger.warning(f"Vector search failed (falling back to keyword only): {e}")

    # 2. Keyword search via PostgreSQL (if db session provided)
    if db is not None:
        try:
            from sqlalchemy import select, or_
            from models.note import Note

            keywords = [w.strip() for w in query.split() if len(w.strip()) > 2]
            if keywords:
                kw_query = select(Note).where(
                    Note.user_id == user_id,
                    or_(
                        *[Note.title.ilike(f"%{kw}%") for kw in keywords],
                        *[Note.content_md.ilike(f"%{kw}%") for kw in keywords],
                    ),
                ).limit(top_k)

                result = await db.execute(kw_query)
                notes = list(result.scalars().all())

                for note in notes:
                    doc_id = note.id
                    if doc_id in results_map:
                        # Boost existing result
                        results_map[doc_id]["keyword_score"] = 1.0
                    else:
                        # Add keyword-only result
                        preview = (note.content_md or "")[:200]
                        results_map[doc_id] = {
                            "id": doc_id,
                            "text": preview,
                            "metadata": {
                                "doc_type": "note",
                                "doc_id": doc_id,
                                "title": note.title,
                                "tags": ",".join(note.tags or []),
                            },
                            "vector_score": 0.0,
                            "keyword_score": 1.0,
                        }
        except Exception as e:
            logger.warning(f"Keyword search failed: {e}")

    # 3. Merge and re-rank: weighted score
    VECTOR_WEIGHT = 0.7
    KEYWORD_WEIGHT = 0.3

    ranked = []
    for doc_id, entry in results_map.items():
        combined_score = (
            VECTOR_WEIGHT * entry["vector_score"]
            + KEYWORD_WEIGHT * entry["keyword_score"]
        )
        ranked.append({
            "id": entry["id"],
            "score": round(combined_score, 4),
            "text": entry["text"],
            "metadata": entry["metadata"],
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked[:top_k]


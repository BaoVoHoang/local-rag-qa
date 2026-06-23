"""ChromaDB-backed vector store (persistent, local)."""
import logging
from typing import List

import chromadb
from chromadb.config import Settings as ChromaSettings

from .config import DATA_DIR

# Chroma 0.5.x ships a posthog telemetry client whose capture() signature is
# incompatible, which spams "Failed to send telemetry event" on stderr. We
# disable telemetry and silence the logger as a belt-and-suspenders measure.
logging.getLogger("chromadb.telemetry").setLevel(logging.CRITICAL)

_client = chromadb.PersistentClient(
    path=str(DATA_DIR / "chroma"),
    settings=ChromaSettings(anonymized_telemetry=False),
)
# Cosine space; we always supply our own embeddings so Chroma's default
# embedding function is never invoked (no model downloads).
_collection = _client.get_or_create_collection(
    name="documents",
    metadata={"hnsw:space": "cosine"},
)


def add_chunks(
    doc_id: str,
    chunks: List[str],
    embeddings: List[List[float]],
    source: str,
) -> None:
    ids = [f"{doc_id}::{i}" for i in range(len(chunks))]
    metadatas = [
        {"doc_id": doc_id, "source": source, "chunk_index": i}
        for i in range(len(chunks))
    ]
    _collection.add(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )


def query(embedding: List[float], k: int) -> List[dict]:
    res = _collection.query(query_embeddings=[embedding], n_results=k)
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]
    hits = []
    for doc, meta, dist in zip(docs, metas, dists):
        hits.append(
            {
                "text": doc,
                "source": meta.get("source"),
                "doc_id": meta.get("doc_id"),
                "chunk_index": meta.get("chunk_index"),
                # cosine distance -> similarity
                "score": 1.0 - float(dist),
            }
        )
    return hits


def list_documents() -> List[dict]:
    res = _collection.get(include=["metadatas"])
    docs: dict = {}
    for meta in res.get("metadatas", []) or []:
        did = meta.get("doc_id")
        if did not in docs:
            docs[did] = {"doc_id": did, "source": meta.get("source"), "chunks": 0}
        docs[did]["chunks"] += 1
    return list(docs.values())


def delete_document(doc_id: str) -> None:
    _collection.delete(where={"doc_id": doc_id})


def count() -> int:
    return _collection.count()

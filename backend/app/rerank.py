"""Cross-encoder reranking of retrieved candidates.

A bi-encoder (the embedding model) scores the query and each chunk separately,
which is fast but imprecise. A cross-encoder reads (query, passage) *together*
and produces a much sharper relevance score. We over-fetch candidates from the
vector store and rerank them down to the final top_k.

The model is loaded lazily on first use. Any failure — sentence-transformers or
torch not installed, model download blocked, runtime error — falls back to the
original embedding order, so the app keeps working regardless.
"""
import logging
from typing import List

from .config import settings

logger = logging.getLogger("app.rerank")

_model = None
_load_failed = False


def _get_model():
    global _model, _load_failed
    if _model is not None or _load_failed:
        return _model
    try:
        from sentence_transformers import CrossEncoder

        logger.info("Loading reranker model %s ...", settings.rerank_model)
        _model = CrossEncoder(settings.rerank_model)
    except Exception as e:  # noqa: BLE001
        logger.warning(
            "Reranker unavailable (%s); falling back to embedding order.", e
        )
        _load_failed = True
        _model = None
    return _model


def rerank(query: str, hits: List[dict], top_k: int) -> List[dict]:
    """Return the top_k hits, reordered by cross-encoder relevance when possible."""
    if not settings.rerank_enabled or len(hits) <= 1:
        return hits[:top_k]
    model = _get_model()
    if model is None:
        return hits[:top_k]
    try:
        pairs = [(query, h["text"]) for h in hits]
        scores = model.predict(pairs)
        for h, s in zip(hits, scores):
            h["rerank_score"] = float(s)
        ranked = sorted(hits, key=lambda h: h["rerank_score"], reverse=True)
        return ranked[:top_k]
    except Exception as e:  # noqa: BLE001
        logger.warning("Rerank failed (%s); falling back to embedding order.", e)
        return hits[:top_k]

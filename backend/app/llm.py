"""Thin wrapper around the OpenAI client pointed at LM Studio.

All network calls are guarded so the app can start and serve even when
LM Studio is not running.
"""
from typing import List, Tuple

from openai import OpenAI

from .config import settings

_client = OpenAI(
    base_url=settings.lmstudio_url,
    api_key=settings.lmstudio_api_key,
    timeout=settings.request_timeout,
)


def get_client() -> OpenAI:
    return _client


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed a batch of texts using the configured embedding model."""
    resp = _client.embeddings.create(model=settings.embed_model, input=texts)
    # Preserve input order.
    return [d.embedding for d in sorted(resp.data, key=lambda d: d.index)]


def health_check() -> Tuple[bool, object]:
    """Return (reachable, detail). Never raises."""
    try:
        models = _client.models.list()
        return True, [m.id for m in models.data]
    except Exception as e:  # noqa: BLE001 - we want to report any failure
        return False, str(e)

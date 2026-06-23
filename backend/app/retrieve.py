"""Query-time retrieval: embed the question, search, then rerank."""
from typing import List, Optional

from . import store
from .config import settings
from .llm import embed_texts
from .rerank import rerank


def retrieve(question: str, top_k: Optional[int] = None) -> List[dict]:
    final_k = top_k or settings.top_k
    qvec = embed_texts([question])[0]
    # Over-fetch candidates when reranking so the cross-encoder has options.
    n = max(settings.retrieve_k, final_k) if settings.rerank_enabled else final_k
    candidates = store.query(qvec, n)
    return rerank(question, candidates, final_k)

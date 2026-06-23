"""Prompt assembly + chat (streaming and non-streaming)."""
import json
from typing import Iterator, List, Optional

from .config import settings
from .llm import get_client
from .retrieve import retrieve

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions using ONLY the provided "
    "context passages. Each passage is labeled with a number like [1], [2]. "
    "Cite the passages you rely on inline using their numbers, e.g. [1]. "
    "If the answer cannot be found in the context, say you don't know based on "
    "the provided documents. Never invent information."
)


def build_messages(question: str, hits: List[dict]) -> List[dict]:
    context = "\n\n".join(f"[{i + 1}] {h['text']}" for i, h in enumerate(hits))
    user = (
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\n"
        "Answer using the context above and cite your sources:"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def citations_payload(hits: List[dict]) -> List[dict]:
    payload = []
    for i, h in enumerate(hits):
        rr = h.get("rerank_score")
        payload.append(
            {
                "index": i + 1,
                "source": h.get("source"),
                "chunk_index": h.get("chunk_index"),
                "score": round(float(h.get("score", 0.0)), 4),
                "rerank_score": round(float(rr), 4) if rr is not None else None,
                "text": h.get("text", ""),
            }
        )
    return payload


def answer_question(question: str, top_k: Optional[int] = None) -> dict:
    """Non-streaming cited answer."""
    hits = retrieve(question, top_k)
    if not hits:
        return {
            "answer": "No documents have been indexed yet. Please upload a "
            "document first.",
            "citations": [],
        }
    client = get_client()
    resp = client.chat.completions.create(
        model=settings.chat_model,
        messages=build_messages(question, hits),
        temperature=0.2,
        stream=False,
    )
    return {
        "answer": resp.choices[0].message.content or "",
        "citations": citations_payload(hits),
    }


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def stream_answer(question: str, top_k: Optional[int] = None) -> Iterator[str]:
    """Server-Sent Events generator: citations first, then streamed tokens."""
    hits = retrieve(question, top_k)
    if not hits:
        yield _sse(
            "error",
            {"message": "No documents indexed yet. Upload a document first."},
        )
        yield _sse("done", {})
        return

    # Send sources immediately so the UI can render the citations panel.
    yield _sse("citations", {"citations": citations_payload(hits)})

    client = get_client()
    try:
        stream = client.chat.completions.create(
            model=settings.chat_model,
            messages=build_messages(question, hits),
            temperature=0.2,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield _sse("token", {"text": delta})
    except Exception as e:  # noqa: BLE001
        yield _sse("error", {"message": f"LM Studio request failed: {e}"})
    yield _sse("done", {})

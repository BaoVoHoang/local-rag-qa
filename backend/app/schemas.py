"""Pydantic request/response models."""
from typing import List, Optional

from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str
    top_k: Optional[int] = None


class Citation(BaseModel):
    index: int
    source: Optional[str] = None
    chunk_index: Optional[int] = None
    score: float  # bi-encoder (embedding) cosine similarity
    rerank_score: Optional[float] = None  # cross-encoder score, if reranked
    text: str


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation]


class UploadResponse(BaseModel):
    doc_id: str
    source: str
    chunks: int


class DocumentInfo(BaseModel):
    doc_id: str
    source: Optional[str] = None
    chunks: int

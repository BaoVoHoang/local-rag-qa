"""Ingestion pipeline: parse -> chunk -> embed -> store."""
import os
import re
import uuid
from pathlib import Path
from typing import List, Optional

import docx
import markdown
from pypdf import PdfReader

from . import store
from .config import settings
from .llm import embed_texts


def extract_text(path: str) -> str:
    """Extract plain text from a supported document."""
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(path)
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if ext == ".docx":
        document = docx.Document(path)
        return "\n".join(p.text for p in document.paragraphs)
    if ext == ".md":
        raw = Path(path).read_text(encoding="utf-8", errors="ignore")
        html = markdown.markdown(raw)
        return re.sub(r"<[^>]+>", " ", html)
    # .txt and any other text-like fallback
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def chunk_text(text: str, size: int, overlap: int) -> List[str]:
    """Split text into overlapping word-windows."""
    words = text.split()
    if not words:
        return []
    step = max(1, size - overlap)
    chunks: List[str] = []
    for i in range(0, len(words), step):
        window = words[i : i + size]
        chunk = " ".join(window).strip()
        if chunk:
            chunks.append(chunk)
        if i + size >= len(words):
            break
    return chunks


def ingest_file(path: str, original_name: Optional[str] = None) -> dict:
    """Parse, chunk, embed and store a single file. Returns ingest summary."""
    source = original_name or os.path.basename(path)
    text = extract_text(path)
    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise ValueError("No extractable text found in document.")
    embeddings = embed_texts(chunks)
    doc_id = uuid.uuid4().hex[:12]
    store.add_chunks(doc_id, chunks, embeddings, source)
    return {"doc_id": doc_id, "source": source, "chunks": len(chunks)}

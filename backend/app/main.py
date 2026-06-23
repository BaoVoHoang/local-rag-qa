"""FastAPI application exposing the RAG endpoints."""
import shutil
from pathlib import Path
from typing import List

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import llm, store
from .chat import answer_question, stream_answer
from .config import DATA_DIR, settings
from .ingest import ingest_file
from .schemas import ChatRequest, ChatResponse, DocumentInfo, UploadResponse

app = FastAPI(title="Local RAG API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt"}


@app.get("/health")
def health() -> dict:
    reachable, detail = llm.health_check()
    return {
        "status": "ok",
        "lmstudio_reachable": reachable,
        "lmstudio_detail": detail,
        "indexed_chunks": store.count(),
        "chat_model": settings.chat_model,
        "embed_model": settings.embed_model,
    }


@app.post("/api/upload", response_model=UploadResponse)
async def upload(file: UploadFile = File(...)) -> dict:
    filename = file.filename or "upload"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: "
            f"{sorted(ALLOWED_EXTENSIONS)}",
        )
    dest = UPLOAD_DIR / filename
    with open(dest, "wb") as out:
        shutil.copyfileobj(file.file, out)
    try:
        return ingest_file(str(dest), original_name=filename)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {e}")


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> dict:
    try:
        return answer_question(req.question, req.top_k)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Chat failed: {e}")


@app.post("/api/chat/stream")
def chat_stream(req: ChatRequest) -> StreamingResponse:
    return StreamingResponse(
        stream_answer(req.question, req.top_k),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/documents", response_model=List[DocumentInfo])
def documents() -> List[dict]:
    return store.list_documents()


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str) -> dict:
    store.delete_document(doc_id)
    return {"deleted": doc_id}


# Serve the built frontend (frontend/dist) same-origin, so the phone hits a
# single URL over Tailscale and the relative /api + /health calls just work.
# Mounted last so it never shadows the API routes above. html=True makes "/"
# return index.html (SPA entrypoint).
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")

# Local RAG — Document Q&A with LM Studio

A full-stack Retrieval-Augmented Generation (RAG) app that answers questions
about **your own documents**, running entirely against a **local** LM Studio
model. Nothing leaves your machine.

- **Backend:** Python · FastAPI · ChromaDB
- **Frontend:** React · TypeScript · Vite · Tailwind CSS
- **LLM + embeddings:** LM Studio (OpenAI-compatible API at `localhost:1234/v1`)

Features: document upload (PDF/DOCX/MD/TXT) → chunk → embed → store; **two-stage
retrieval** (bi-encoder search + **cross-encoder reranking**); question answering
with **streaming** responses and **inline source citations**; document
management; and a **retrieval evaluation** script (recall@k + hit@1).

### How reranking works

Embedding (bi-encoder) similarity is fast but coarse. So retrieval is two-stage:

1. **Retrieve** `RETRIEVE_K` (default 12) candidate chunks by embedding cosine
   similarity.
2. **Rerank** them with a **cross-encoder** that reads each `(question, chunk)`
   pair jointly and produces a sharper relevance score, keeping the best
   `TOP_K` (default 4) as context.

The reranker model loads lazily and **fails open**: if `sentence-transformers`/
torch isn't installed or the model can't download, retrieval falls back to plain
embedding order and the app keeps working. Toggle it with `RERANK_ENABLED`.

---

## Architecture

```
React UI ──upload──▶ FastAPI ──parse→chunk→embed→store──▶ ChromaDB
   │  ◀──SSE stream── /api/chat/stream
   └─ ask question ──▶ embed query → top-k search → build context
                       → LM Studio (chat) → stream tokens + citations
                                  │
                              LM Studio (chat + embeddings)
```

---

## Prerequisites

1. **Python 3.9+** (the project was built and tested on 3.9).
2. **Node.js 18+** and npm — required for the frontend.
   - A self-contained Node toolchain was downloaded to `.tools/node/` during
     setup (gitignored), and the frontend was built and run successfully against
     it. To use your own system Node instead, install it from
     <https://nodejs.org> (or `brew install node`) and just run the frontend
     steps below — nothing is tied to the local toolchain.
3. **LM Studio** — <https://lmstudio.ai>
   - Download a **chat model** (e.g. a Llama / Qwen / Mistral instruct model).
   - Download an **embedding model** (e.g. `nomic-embed-text` or
     `text-embedding-nomic-embed-text-v1.5`).
   - Open the **Developer / Local Server** tab and click **Start Server**
     (default `http://localhost:1234`). Make sure both the chat and embedding
     models are loaded/available.
   - Copy the exact model identifiers shown in LM Studio into `backend/.env`
     (`CHAT_MODEL` and `EMBED_MODEL`).

> The backend starts and serves even when LM Studio is **not** running — the
> `/health` endpoint reports `lmstudio_reachable: false`. Upload and chat will
> return clear errors until LM Studio is up.

---

## Backend — setup & run

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# edit .env so CHAT_MODEL / EMBED_MODEL match LM Studio, then:
uvicorn app.main:app --reload --port 8000
```

- API docs (Swagger): <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

---

## Frontend — setup & run

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` and `/health` to the backend
on port 8000, so run the backend first.

---

## Configuration (`backend/.env`)

| Variable          | Default                       | Meaning                                   |
| ----------------- | ----------------------------- | ----------------------------------------- |
| `LMSTUDIO_URL`    | `http://localhost:1234/v1`    | LM Studio OpenAI-compatible base URL      |
| `LMSTUDIO_API_KEY`| `lm-studio`                   | Ignored locally, but required by client   |
| `CHAT_MODEL`      | `local-model`                 | Chat model id (match LM Studio exactly)   |
| `EMBED_MODEL`     | `nomic-embed-text`            | Embedding model id                        |
| `CHUNK_SIZE`      | `120`                         | Words per chunk                           |
| `CHUNK_OVERLAP`   | `20`                          | Word overlap between chunks               |
| `TOP_K`           | `4`                           | Final chunks used as context (after rerank)|
| `RETRIEVE_K`      | `12`                          | Candidates fetched before reranking       |
| `RERANK_ENABLED`  | `true`                        | Toggle the cross-encoder reranker         |
| `RERANK_MODEL`    | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Reranker model (HuggingFace)     |
| `REQUEST_TIMEOUT` | `60`                          | Seconds before an LM Studio call times out|
| `CORS_ORIGINS`    | `http://localhost:5173,...`   | Allowed frontend origins                  |

---

## API reference

| Method   | Path                      | Description                                   |
| -------- | ------------------------- | --------------------------------------------- |
| `GET`    | `/health`                 | Status, LM Studio reachability, chunk count   |
| `POST`   | `/api/upload`             | Multipart file upload → ingest. Returns chunks|
| `POST`   | `/api/chat`               | `{question}` → non-streaming cited answer     |
| `POST`   | `/api/chat/stream`        | `{question}` → SSE stream (citations + tokens)|
| `GET`    | `/api/documents`          | List indexed documents                        |
| `DELETE` | `/api/documents/{doc_id}` | Delete a document and its chunks              |

**SSE events** from `/api/chat/stream`: `citations` (sent first), then many
`token` events, an optional `error`, and a final `done`.

---

## Evaluation

`eval.py` ingests `data/sample.txt`, runs ~17 ground-truth questions, and reports
two metrics **baseline vs. reranked**:

- **recall@k** — does *any* retrieved chunk contain the expected answer?
- **hit@1** — does the *top-ranked* chunk contain it? (This is what reranking
  improves: better ordering.)

Requires LM Studio running (for embeddings).

```bash
cd backend
source .venv/bin/activate
python eval.py            # uses TOP_K from .env
python eval.py --k 2 4 6  # compare several k values
```

Use it to quantify impact for your resume — e.g. "added cross-encoder reranking,
improving hit@1 from X% to Y%."

---

## Project structure

```
backend/
  app/
    config.py     settings from .env
    llm.py        OpenAI client → LM Studio (embeddings + health)
    store.py      ChromaDB wrapper (add / query / list / delete)
    ingest.py     parse → chunk → embed → store
    retrieve.py   embed query → similarity search → rerank
    rerank.py     cross-encoder reranking (lazy load, graceful fallback)
    chat.py       prompt assembly + streaming/non-streaming answers
    schemas.py    Pydantic models
    main.py       FastAPI app + routes + CORS
  data/           sample.txt, chroma/ (created), uploads/ (created)
  eval.py         retrieval recall@k harness
  requirements.txt
  .env / .env.example
frontend/
  src/
    api.ts        fetch + SSE client
    types.ts      shared types
    App.tsx       layout: sidebar (upload, docs, health) + chat
    components/    ChatWindow, MessageBubble, Citations, FileUpload, DocumentList
```

---

## Manual test checklist

1. Start LM Studio server with a chat **and** an embedding model loaded.
2. Set `CHAT_MODEL` / `EMBED_MODEL` in `backend/.env` to match.
3. Start backend → visit `/health`, confirm `lmstudio_reachable: true`.
4. Start frontend → the sidebar badge turns green.
5. Upload `backend/data/sample.txt` (or drag your own file) → it appears under
   "Indexed documents" with a chunk count.
6. Ask: *"Who is the CEO of Northwind Robotics?"* → answer streams in and cites a
   source; click **Show sources** to expand the cited chunks.
7. Ask something not in the docs → the model says it doesn't know.
8. Delete the document → it disappears and chunk count drops.
9. Run `python eval.py` → see `recall@k` reported.
```

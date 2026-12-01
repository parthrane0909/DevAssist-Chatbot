# DevAssist Chatbot

A local-first RAG chatbot for programming assistance: upload documents, ask
questions, and get streamed answers grounded in your own files.

**Stack:** Vue 3 (Composition API, TS) + Vite + TailwindCSS + Pinia ·
FastAPI + Pydantic v2 · sentence-transformers `all-MiniLM-L6-v2` + FAISS (CPU,
in-memory) · Groq or mock LLM · WebSocket streaming.

See [`REQUIREMENTS.md`](REQUIREMENTS.md) for the full requirement set and
[`PLAN.md`](PLAN.md) for the architecture and implementation plan.

---

## Quick start

### 1. Backend (Python 3.11+)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # then edit — see "Configuration"
```

Run in **mock** mode (no API key needed, fully local):

```bash
LLM_PROVIDER=mock uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Or in **Groq** mode (live LLM): set `LLM_PROVIDER=groq` and `GROQ_API_KEY` in
`.env`, then start uvicorn the same way. The server **fails fast at startup**
if `LLM_PROVIDER=groq` without a key — it never silently falls back to mock.

### 2. Frontend (Node 20+)

```bash
cd frontend
npm install
npm run dev                   # serves http://localhost:5173
```

The frontend talks to `http://localhost:8000` by default
(`frontend/.env` → `VITE_API_BASE_URL`). Open <http://localhost:5173>.

> First backend start downloads the embedding model (~90 MB) on demand.

---

## Configuration

### Backend (`backend/.env`)

| Variable | Default | Notes |
|---|---|---|
| `LLM_PROVIDER` | `mock` (code default) | `groq` or `mock`. `.env.example` ships `groq`. |
| `GROQ_API_KEY` | — | Required when `LLM_PROVIDER=groq`. Backend-only; never sent to the browser. |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq chat model. |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Local embeddings, no cloud calls. |
| `MAX_FILE_SIZE_MB` | `5` | Upload limit (5 MiB). Exceeding → HTTP 413. |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `500` / `50` | Characters, per spec. |
| `TOP_K` | `3` | Retrieved chunks per question. |
| `MAX_RAG_CONTEXT_TOKENS` | `3900` | RAG context budget in the system prompt. |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | Comma-separated origins; enforced for HTTP CORS **and** the WebSocket handshake. |

Secrets live only in `backend/.env` (git-ignored). The frontend
`.env.example` contains no secrets by design.

### Mock vs Groq

| | `mock` | `groq` |
|---|---|---|
| Needs API key | no | yes (fails fast if missing) |
| Network calls | none (except local embedding) | Groq API for chat completions |
| Answer style | deterministic canned reply | real streamed LLM output |
| Used by | tests, local dev, CI | production-style runs |

There is **no automatic fallback**: if you ask for Groq and the key is
missing or rate-limited, you get an explicit error event, not mock output.

---

## Running the tests

```bash
# Backend — 170 tests (unit + integration)
cd backend && ./.venv/bin/python -m pytest -q

# Frontend — 56 tests + lint + typecheck + build
cd frontend
npm run test
npm run lint          # eslint, zero warnings allowed
npm run typecheck     # vue-tsc --noEmit
npm run build         # typecheck + vite build
```

All commands above were executed against this repository; results are recorded
in the final engineering report.

---

## API

Base URL: `http://localhost:8000`

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness + non-sensitive status |
| `POST` | `/sessions` | Create a chat session → `{session_id}` (201) |
| `DELETE` | `/sessions/{session_id}` | Delete a session and all its data |
| `POST` | `/upload` | Multipart upload: `session_id` + `file` → `{document_id, chunks_processed}` |
| `DELETE` | `/documents/{document_id}?session_id=` | Remove one document and its vectors |
| `WS` | `/ws/chat?session_id=<UUID>` | Streaming chat (see below) |

Limits and errors: unsupported extension → `415`, file > 5 MiB → `413`, empty
file → `400`, malformed PDF → `422`, unknown session → `404`.

All state is **in-memory**: restarting the backend wipes sessions,
documents, and chat history (verified — see report).

---

## WebSocket protocol

Connect: `ws://localhost:8000/ws/chat?session_id=<UUID>`

**Client → server** (one JSON message per question):

```json
{"message": "your question"}
```

**Server → client** (event stream):

| Event | Shape |
|---|---|
| started | `{"status": "started"}` |
| token | `{"token": "...", "status": "streaming"}` (repeated) |
| done | `{"status": "done"}` |
| error | `{"status": "error", "message": "..."}` |

- An unknown/foreign session is rejected with close code **4404** (accepted,
  then closed, so browsers observe the code).
- A disallowed `Origin` header is rejected with close code **4403** (accepted,
  then closed); a missing `Origin` (non-browser client) is allowed.
- Malformed or over-long payloads produce an `error` event; the connection
  stays open, and every accepted request reaches a terminal `done` or `error`.
- When the LLM provider reports a rate limit, the error event carries exactly:
  `Traffic is high. Please wait 10 seconds before asking again.`
  (The backend makes at most one bounded retry when the provider supplies a
  `retry-after` hint of ≤ 10 s, then surfaces this message.)
- Sessions are fully isolated: documents, vectors, history, and chat
  connections never cross sessions.

---

## How RAG works here

1. **Upload** → extract text (txt/md/pdf via PyMuPDF) → chunk into
   500-char windows with 50-char overlap.
2. **Embed** each chunk with `all-MiniLM-L6-v2` (local) → store vectors in a
   per-session in-memory FAISS `IndexFlatIP` (normalized → cosine similarity).
3. **Question** → embed the query → retrieve `TOP_K=3` chunks → cap the
   assembled context at `MAX_RAG_CONTEXT_TOKENS=3900`.
4. **Prompt** → system prompt (programming-only instructions + guarded RAG
   context block) + user message → LLM streams tokens over WebSocket.
5. The system prompt instructs the model to decline non-programming topics
   politely; under `mock` this is enforced at prompt-construction level.

---

## Project layout

```
├── REQUIREMENTS.md          # numbered requirements + traceability
├── PLAN.md                  # architecture & implementation plan
├── README.md                # this file
├── backend/
│   ├── app/
│   │   ├── api/routes/      # health, sessions, upload
│   │   ├── api/websocket/   # /ws/chat
│   │   ├── core/            # config, exceptions, logging, state
│   │   ├── models/          # session, document, chunk
│   │   ├── repositories/    # document + FAISS vector stores
│   │   ├── schemas/         # Pydantic request/response/event models
│   │   └── services/        # extraction, chunking, embedding, retrieval,
│   │                        # prompt, llm (groq|mock), session, document
│   └── tests/               # pytest: unit + integration
└── frontend/
    ├── src/
    │   ├── components/      # Sidebar, UploadPanel, ChatWindow, ...
    │   ├── composables/     # useSession, useDocuments
    │   ├── services/        # api, markdown, chatSocket
    │   └── stores/          # Pinia chatStore
    └── tests/               # Vitest incl. fake WebSocket harness
```

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Startup error: `GROQ_API_KEY is required` | Set `LLM_PROVIDER=mock`, or add the key to `backend/.env`. |
| Frontend can't reach API | Confirm uvicorn runs on `127.0.0.1:8000` and `VITE_API_BASE_URL` matches. |
| CORS error in browser | `ALLOWED_ORIGINS` must include your frontend origin (`http://localhost:5173`). |
| Upload → 413 | File exceeds 5 MiB limit. |
| Upload → 415 | Only `.txt`, `.md`, `.pdf` accepted. |
| WS closes with 4404 | Session doesn't exist (or was wiped by a backend restart) — create a new one. |
| `rate_limited` error | Wait 10 seconds and ask again. |
| Slow first request | Embedding model downloads/loads on first use. |
| Port already in use | `pkill -f "uvicorn app.main"` or stop the other process on :8000/:5173. |

---

## Known limitations

- **No persistence** — all state is in-memory; restart clears everything
  (required by spec: no DB, no permanent file storage).
- **No authentication** — anyone who can reach the port can use it.
- **Groq path unverified live** — no API key was available during development;
  Groq integration is covered by unit/integration tests with a stubbed client
  only. The mock provider is used for all live E2E runs.
- **Programming-only refusal** is verifiable only at prompt-construction
  level under the mock provider.
- Rate-limit handling is provider-driven: the exact spec message is surfaced
  when the LLM reports a rate limit (there is no client-side cooldown timer).

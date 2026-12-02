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

cp -n .env.example .env         # then edit — see "Configuration"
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
│   │   ├── api/routes/      # health (+/status), sessions, upload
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

## Testing

```bash
# backend (mock-forced; no paid API calls) — 232 passed
cd backend && ./.venv/bin/python -m pytest -q

# frontend — 75 passed, lint clean, typecheck clean, build OK
cd frontend && npm run test && npm run lint && npm run typecheck && npm run build
```

**Real Groq smoke** (not part of the automated suite): start backend in `groq` mode, then verify `/status`, a programming question (streamed + `done`, no mock), app-error→success on the same WebSocket, a RAG upload + `sources`, and programming-only refusal. Clearly distinguish this real-provider check from mocked-SDK tests. **Browser layout numeric checks run separately via headless Chrome CDP; pixel visual QA is not part of automated tests**.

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
- **Groq verified live in this environment** (`provider=groq`, real streamed
  inference, `done`, no mock, no silent fallback, app-error→success on the
  same WebSocket, RAG `sources`, programming-only refusal). **You must verify
  your own key + model**; `provider_initialized` ≠ key-valid/reachable
  (proven by a real call). Automated tests use a **stubbed Groq SDK**, and
  are not real-API verification. Transient real `llm_unavailable` (provider
  5xx / network) cannot be forced deterministically.
- **Programming-only refusal** is **prompt-level** enforcement (not a
  guaranteed adversarial security boundary).
- Rate-limit handling is provider-driven: the exact spec message is surfaced
  when the LLM reports a rate limit (there is no client-side cooldown timer).

---

## Phase 4/5 UI + UX (implemented; browser visual QA NOT verified)

Professional 4-panel developer workspace (**lavender outer + dark `#211A2B` shell + light workspace + `#7653A5` purple**, Tailwind v4 tokens): **icon rail · knowledge sidebar · main chat · collapsible context panel** (responsive; sidebars→drawers on small screens; only working destinations; no fake controls). Context panel shows **real** conversation/knowledge/**retrieved sources** (additive WS `sources` event; `grounded`; no invented scores/citations; not-grounded when none)/safe provider+model. **Markdown** + **syntax highlighting** (incl. C++/C#/Python/JS/TS/Java/SQL/HTML/CSS/Bash/JSON/YAML) + **copy-code** (exact, feedback; sanitized). **Generation vs connection states separate**; **Retry** for failed messages (no dup session/user/assistant; disabled during generation; progress). **New session / delete session**. No redesign-in-name-only; existing RAG/WS/Groq/protocol preserved.

**Layout numeric + computed-style verified via headless Chrome CDP at 1440/1280/768/390 (no horizontal overflow, structure, real colors, 20px radius); pixel-level visual QA NOT verified** (no image input; not claimed).

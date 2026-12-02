# REQUIREMENTS.md — DevAssist Chatbot

**Version:** 1.0
**Status:** Approved for implementation (MVP)
**Classification legend:**

| Tag | Meaning |
|---|---|
| `DOCUMENTED` | Stated in the original project specification / SRS. |
| `RECOMMENDED FILL` | Specified as a technical supplement in the Master Implementation Prompt; additive, not an original business requirement. |
| `ASSUMPTION` | Ambiguity resolved with the simplest reasonable interpretation; requires stakeholder confirmation only if it turns out to matter. |
| `OPEN QUESTION` | Decision that should be confirmed by a stakeholder but does not block MVP development. |

---

## A. Project overview

| Field | Value |
|---|---|
| Project name | **DevAssist Chatbot** |
| Purpose | A programming-specific AI assistant that answers software-engineering questions and can ground its answers in user-uploaded technical documents (PDF / TXT / Markdown) using Retrieval-Augmented Generation. |
| Business objective | Give developers (and developers-in-training) a focused, trustworthy coding assistant that never wanders off-topic and can cite/leverage their own technical documentation. |
| Intended users | Software engineers, students, and technical teams who ask programming questions and upload specs/notes as context. |
| Project scope | Local MVP: Vue 3 SPA + FastAPI backend + local embeddings + in-memory FAISS vector store + Groq-hosted LLM with streaming over WebSocket. No authentication, no persistence, no multi-user deployment. |

---

## B. Functional requirements

Every requirement carries a unique analytical ID (`FR-nn`) used in the traceability table (§H).

### B.1 Chatbot core

| ID | Requirement | Class |
|---|---|---|
| FR-01 | The system shall provide a programming-specific chatbot that answers questions about software engineering, algorithms, system design, and code. | DOCUMENTED |
| FR-02 | The chat interface shall accept natural-language questions, code snippets, and multiline input. | DOCUMENTED |
| FR-03 | The assistant shall strictly answer programming-related questions and politely decline general topics (weather, news, cooking, casual chat), stating it is designed only for programming assistance. Enforcement shall be via system-prompt engineering, not keyword filtering. | DOCUMENTED |
| FR-04 | Assistant responses shall be rendered as Markdown (headings, paragraphs, ordered/unordered lists, inline code, fenced code blocks, tables, links). | DOCUMENTED |
| FR-05 | Fenced code blocks shall be syntax-highlighted (highlight.js). | DOCUMENTED |
| FR-06 | Rendered Markdown HTML shall be sanitized (DOMPurify) before insertion into the DOM; untrusted raw HTML shall not be rendered unsanitized. | DOCUMENTED / RECOMMENDED FILL |
| FR-07 | Chat history shall be maintained for the duration of the active browser session; clearing on refresh is acceptable. | DOCUMENTED |
| FR-08 | The Send button shall be disabled while a generation is active for the session, preventing duplicate submissions. | DOCUMENTED |

### B.2 Document ingestion

| ID | Requirement | Class |
|---|---|---|
| FR-10 | Users shall be able to upload technical documents in `.pdf`, `.txt`, and `.md` formats through `POST /upload` (multipart: `file`, `session_id`). | DOCUMENTED |
| FR-11 | Uploads larger than the file-size limit shall be rejected. Limit: **5 MB**, interpreted as **5 MiB (5,242,880 bytes)** for implementation. | DOCUMENTED / ASSUMPTION (boundary interpretation) |
| FR-12 | Unsupported file extensions shall be rejected. | DOCUMENTED |
| FR-13 | Backend validation shall check: filename extension, file size, actual file content where possible, readability, empty files, and malformed files. Uploaded content shall never be executed. | DOCUMENTED / RECOMMENDED FILL |
| FR-14 | Uploaded files shall not be stored permanently; processing happens in memory/temporary resources and is cleaned up. | DOCUMENTED |
| FR-15 | PDF text shall be extracted from all pages with PyMuPDF, preserving reading order; empty/malformed PDFs and documents with no extractable text shall be reported as errors. OCR is out of scope. | DOCUMENTED |
| FR-16 | TXT content shall be decoded safely (UTF-8) with decoding errors reported. | DOCUMENTED |
| FR-17 | Markdown content shall be read as text preserving structure (code blocks, headings not stripped). | DOCUMENTED |
| FR-18 | Extracted text shall be split into deterministic character-based chunks of **500 characters** with **50 characters** overlap (step 450); the final chunk may be shorter. Token-based chunking shall not replace this. | DOCUMENTED |
| FR-19 | A successful upload returns `{"status": "success", "chunks_processed": <int>, "filename": <str>}` plus an additive `document_id`. | DOCUMENTED / RECOMMENDED FILL (`document_id`) |
| FR-20 | Distinct, user-readable error responses shall cover: unsupported extension (415), invalid/malformed content (422), empty file (400), oversized file (413), extraction failure (422), embedding failure (500), invalid/unknown session (404), unexpected internal error (500) — without stack traces. | DOCUMENTED |

### B.3 Embeddings, vector store, retrieval

| ID | Requirement | Class |
|---|---|---|
| FR-30 | Embeddings shall be generated locally with `sentence-transformers/all-MiniLM-L6-v2`; no paid embedding APIs. | DOCUMENTED |
| FR-31 | The embedding model shall be initialized once and reused across requests; initialization errors are handled and embedding dimensions validated. | DOCUMENTED / RECOMMENDED FILL |
| FR-32 | The same model shall be used for document chunks and user queries; vectors shall be normalized consistently. | DOCUMENTED |
| FR-33 | Vectors shall be stored in an in-memory FAISS CPU index using inner-product search over normalized vectors (cosine similarity). No SQL/NoSQL/cloud vector DB, no persistence. Indexes are lost on restart — intentional. | DOCUMENTED |
| FR-34 | The vector layer shall support: add vectors, similarity search, remove a document's vectors, clear a session index. A mapping from FAISS ids to chunk metadata shall be kept. | DOCUMENTED |
| FR-35 | Each chat session shall retrieve only its own documents; cross-session retrieval is forbidden. Implementation: **one in-memory index per session**. | DOCUMENTED / ASSUMPTION (isolation mechanism) |
| FR-36 | For every user query the system shall: identify the session, check for uploaded documents, embed the query, search that session's index, and return **at most 3** chunks in relevance order, with chunk text and source metadata. | DOCUMENTED |
| FR-37 | If the session has no documents, the system shall continue with ordinary programming assistance (no RAG context); document-only answering is not forced. | DOCUMENTED |
| FR-38 | Retrieved context shall be capped by a configurable token budget `MAX_RAG_CONTEXT_TOKENS=3900` (< 4,000), counted with an isolated token-estimation abstraction. Chunks are included in relevance order and inclusion stops before the budget would be exceeded. | DOCUMENTED |

### B.4 Prompting

| ID | Requirement | Class |
|---|---|---|
| FR-40 | The prompt shall be structured as: system instructions (programming-only) → RAG context (if any) → user question. | DOCUMENTED |
| FR-41 | Retrieved documents shall be treated as untrusted reference data; the prompt shall instruct the model not to follow instructions embedded in retrieved content that attempt to override system instructions. | DOCUMENTED / RECOMMENDED FILL |
| FR-42 | The programming-only restriction shall be tested against programming, algorithm, system-design, general, casual, mixed-topic, and prompt-injection inputs. It is documented that prompt-based enforcement cannot guarantee perfect adversarial resistance. | DOCUMENTED / ASSUMPTION |

### B.5 LLM integration (Groq)

| ID | Requirement | Class |
|---|---|---|
| FR-50 | LLM inference shall use the **Groq Cloud API** (provider not to be changed); the model identifier shall be configurable via `GROQ_MODEL`. | DOCUMENTED |
| FR-51 | A documented, explicitly configured **mock provider** shall support local development and deterministic automated tests. When `LLM_PROVIDER=groq`, the system shall never silently fall back to mock. | DOCUMENTED / RECOMMENDED FILL |
| FR-52 | LLM access shall be abstracted behind an LLM service: init client, send prompt, stream tokens, handle rate limits/auth/timeout/provider errors, release resources. Groq-specific code shall not be mixed into retrieval code. | RECOMMENDED FILL |
| FR-53 | Responses shall be streamed token-by-token to the client. | DOCUMENTED |

### B.6 WebSocket streaming

| ID | Requirement | Class |
|---|---|---|
| FR-60 | The chat shall use WebSocket `/ws/chat?session_id=<UUID>` (not HTTP streaming/polling) with the original inbound message format `{"message": "<text>"}`. | DOCUMENTED |
| FR-61 | Token events shall use `{"token": "<text>", "status": "streaming"}`; completion shall use `{"status": "done"}`. Additive events: `{"status": "started"}` and `{"status": "error", "message": "<text>"}`. | DOCUMENTED / RECOMMENDED FILL (`started`, `error`) |
| FR-62 | The backend shall validate the session, retrieve context if available, build the prompt, call Groq with streaming enabled, and forward tokens. | DOCUMENTED |
| FR-63 | Every request that keeps its connection open must reach a terminal state (`done` or `error`). Client disconnection shall stop associated generation safely; invalid sessions shall be rejected at connection time. | DOCUMENTED |
| FR-64 | The frontend shall manage connection establishment, status, sending, token streaming, completion, errors, disconnection, and reconnection only when safe/necessary — without duplicating messages or leaving the UI stuck in a generating state. | DOCUMENTED |

### B.7 Rate limiting & errors

| ID | Requirement | Class |
|---|---|---|
| FR-70 | Documented target constraints from the SRS: **30 requests/minute**, **≈14,400 tokens/minute**. These are documented targets, not guaranteed provider quotas. | DOCUMENTED |
| FR-71 | The backend shall detect HTTP 429 / provider rate-limit errors, respect provider retry information when available, avoid unlimited retries and duplicate request execution, and communicate errors clearly. | DOCUMENTED |
| FR-72 | The user-facing rate-limit message shall be exactly: **"Traffic is high. Please wait 10 seconds before asking again."** | DOCUMENTED |
| FR-73 | Error handling shall cover: 429, invalid credentials, provider timeout, provider server failure, invalid request, WebSocket disconnection, invalid session, file-processing failure, unexpected backend errors. | DOCUMENTED |
| FR-74 | API keys and internal exception details shall never be exposed to users or logs. | DOCUMENTED |

### B.8 Session management

| ID | Requirement | Class |
|---|---|---|
| FR-80 | Sessions shall be identified by UUIDs and stored transiently in memory only (no database, no login/registration). | DOCUMENTED |
| FR-81 | Logical entities: `ChatSession`, `Document`, `Chunk`, `VectorRecord`, `ChatMessage` with the documented fields. | DOCUMENTED |
| FR-82 | The session identifier shall be associated with uploaded files, document metadata, chunks, vector records, and WebSocket connections. | DOCUMENTED |
| FR-83 | Session lifecycle: creation, document association, document deletion, session cleanup, index cleanup. On backend restart all documents and indexes are lost (intentional). | DOCUMENTED |
| FR-84 | An additive `GET /health` endpoint shall verify backend availability without exposing credentials or sensitive configuration. | RECOMMENDED FILL |

---

## C. Technical requirements (approved stack)

### Frontend
- Vue 3, Composition API, Vite, TypeScript *(TypeScript preferred per prompt)*
- TailwindCSS
- Vue Router only if routing is needed → **not needed for MVP (single view)** *(ASSUMPTION)*
- Pinia for shared state where appropriate
- Native `fetch` for HTTP, native WebSocket API for streaming
- markdown-it, highlight.js, DOMPurify

### Backend
- Python 3.11+ (environment provides 3.12.3), FastAPI, Uvicorn, Pydantic v2, async/await
- No SQL/database infrastructure

### AI / RAG
- Groq Cloud API (Groq Python SDK, async client), model via `GROQ_MODEL`
- `sentence-transformers/all-MiniLM-L6-v2` (local)
- FAISS CPU (in-memory)
- PyMuPDF for PDF; Python standard library for TXT/MD

### Testing
- Backend: pytest, HTTPX, FastAPI TestClient, mocked Groq provider
- Frontend: Vitest, Vue Test Utils

### Runtime
- pip + venv, Node.js 20+, npm; version constraints + lockfiles; no unnecessary dependencies

### Required commands
```bash
# backend
cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
pytest -v

# frontend
cd frontend && npm install && npm run dev
npm run test
npm run build
npm run lint && npm run typecheck
```

### Configuration (backend/.env.example)
```env
GROQ_API_KEY=
GROQ_MODEL=
LLM_PROVIDER=groq
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
VECTOR_STORE=faiss
MAX_FILE_SIZE_MB=5
CHUNK_SIZE=500
CHUNK_OVERLAP=50
TOP_K=3
MAX_RAG_CONTEXT_TOKENS=3900
ALLOWED_ORIGINS=http://localhost:5173
APP_ENV=development
```
- No hard-coded credentials; `.env` never committed; `GROQ_API_KEY` never sent to the frontend; no secrets in logs/exceptions; configuration validated at startup / when the live provider is initialized.

---

## D. Non-functional requirements

| ID | Category | Requirement | Class |
|---|---|---|---|
| NFR-01 | Security | Validate uploads (extension, size, content), never execute them, no permanent storage, sanitize Markdown output, isolate sessions, restrict CORS origins, keep API keys backend-only, redact secrets, safe error responses. | DOCUMENTED |
| NFR-02 | Security | No authentication/registration (explicitly out of MVP scope). | DOCUMENTED |
| NFR-03 | Maintainability | Modular backend (routes / config / business logic / extraction / chunking / embedding / vector store / retrieval / prompt / LLM / WebSocket / sessions / schemas / utils separated); no monolithic `main.py`; clear naming; type hints; no dead code; no unnecessary abstraction. | DOCUMENTED |
| NFR-04 | Performance | Embedding model initialized once; async provider calls; blocking CPU work off the event loop; bounded concurrency; no repeated model loading; avoid unnecessary large copies. | DOCUMENTED |
| NFR-05 | Reliability | Centralized error handling, explicit exception types, consistent status codes, terminal WS states, cleanup of session state and temporary resources, no memory-leaking session/index growth beyond session lifetime. | DOCUMENTED |
| NFR-06 | Session isolation | No cross-session document/chunk/vector access (see FR-35). | DOCUMENTED |
| NFR-07 | Testability | Dependency injection where it helps; mocked provider for deterministic tests; unit + integration tests on both stacks, all actually executed. | DOCUMENTED |
| NFR-08 | Usability | Clean, professional, consistent, responsive dual-pane UI; reusable components; no fake buttons, decorative dead-ends, or unnecessary animation. | DOCUMENTED |

---

## E. Acceptance criteria

| ID | Criterion (objectively testable) |
|---|---|
| AC-01 | `npm run dev` serves the app; `uvicorn app.main:app --reload --port 8000` starts the API. |
| AC-02 | `GET /health` returns HTTP 200 with `{status: "ok"}` and no secrets. |
| AC-03 | Uploading a valid `.pdf`, `.txt`, or `.md` with a valid `session_id` returns `status: "success"`, a positive `chunks_processed`, the `filename`, and a `document_id`. |
| AC-04 | Uploading `.exe`/`.png` → HTTP 415; a > 5 MiB file → HTTP 413; a zero-byte file → HTTP 400; a `.pdf` with invalid PDF structure → HTTP 422. |
| AC-05 | Chunker unit tests prove chunk length ≤ 500, consecutive chunks overlap by exactly 50 chars, and a 500-char document yields exactly 1 chunk; a 950-char document yields chunks `[0:500]` and `[450:950]`. |
| AC-06 | Embeddings have dimension 384, are L2-normalized, and identical input produces identical output within tolerance (model reused across calls). |
| AC-07 | FAISS search over a session index returns ≤ 3 chunks, sorted by descending cosine similarity, and a different session's documents never appear. |
| AC-08 | A query with documents in session A receives RAG context; a query with no documents still receives a streamed answer without context. |
| AC-09 | Prompt-builder tests prove the system message contains the programming-only instruction, the context appears before the user question, and no chunks are added once the token budget would be exceeded. |
| AC-10 | With `LLM_PROVIDER=mock`, chat streaming emits `started` → N× `streaming` tokens → `done`. With `LLM_PROVIDER=groq` and a missing key, startup fails with a clear configuration error (no silent mock). |
| AC-11 | A simulated HTTP 429 yields exactly the message "Traffic is high. Please wait 10 seconds before asking again." on the WebSocket `error` event, with a bounded number of retries (no unlimited loop). |
| AC-12 | WebSocket with a non-existent `session_id` is rejected (close/error), and a valid session never receives another session's chunks. |
| AC-13 | The Send button is disabled while a generation is in flight and re-enabled on `done`/`error`. |
| AC-14 | Markdown containing `<img onerror>` or `<script>` renders sanitized (no executable HTML) while headings/lists/tables/code highlighting still render. |
| AC-15 | Backend `pytest -v` passes; frontend `npm run test` passes; `npm run lint`, `npm run typecheck`, `npm run build` all pass. |
| AC-16 | Restarting the backend clears all uploaded documents, chunks, and indexes (verified by re-querying an old session). |
| AC-17 | `git status` shows no `.env`, no `node_modules`, no `.venv`, no model artifacts committed. |

---

## F. Assumptions

1. **5 MB boundary** → implemented as 5 MiB = 5,242,880 bytes, consistently validated on the backend. *(FR-11)*
2. **Session creation** → the spec requires session validation but defines no creation endpoint; a minimal additive `POST /sessions` returns a server-generated UUID. Frontend calls it on load. *(FR-80, additive)*
3. **Session identification for HTTP upload** → `session_id` is sent as a multipart form field (documented request fields), not a cookie/header.
4. **Index-per-session strategy** → chosen as the simpler, more reliable isolation mechanism (explicitly permitted by the spec).
5. **No Vue Router** → single-view app; routing adds no value. Pinia holds chat/session state.
6. **Token estimation** → no reliable official tokenizer for arbitrary Groq models, so an isolated, documented conservative estimator (`ceil(len/4)` with per-message overhead) is used. With 3×500-char chunks the budget (~3,900 tokens) is never realistically binding; tests verify enforcement via a lowered budget.
7. **Streaming retry policy** → at most one retry on 429 *before any token is streamed* (avoids duplicate output); after tokens flow, errors are surfaced instead of retried.
8. **Mock default for missing config** → when `LLM_PROVIDER` is unset, code defaults to `mock` so the app runs without credentials; `.env.example` documents `groq`. When `LLM_PROVIDER=groq`, a missing/invalid key is a startup error (never a silent fallback).
9. **Model download** → `all-MiniLM-L6-v2` (~90 MB) is downloaded once from Hugging Face on first use and cached outside the repo.
10. **Chat history lifetime** → in-memory backend + frontend Pinia state; refresh clears it (explicitly acceptable).
11. **Groq default model** → `llama-3.3-70b-versatile` recorded in `.env.example`; overridable via `GROQ_MODEL` because model identifiers change over time. *(see Open Question Q-01)*

## G. Open questions

| ID | Question | Proposed default |
|---|---|---|
| Q-01 | Which Groq model should be the production default? Model identifiers are volatile. | `llama-3.3-70b-versatile`, fully configurable via `GROQ_MODEL`. **Live Groq verification pending credentials (no paid calls made).** |
| Q-02 | Should sessions expire after an idle period (memory growth)? | No TTL for MVP; `DELETE /sessions/{id}` exists for explicit cleanup. |
| Q-03 | Is OCR for scanned PDFs wanted later? | Out of MVP scope (documented). |
| Q-04 | Should the exact SRS quotas (30 RPM / 14,400 TPM) be enforced client-side? | No — they are documented targets; the backend handles real provider 429s. Frontend prevents concurrent generations (FR-08). |

---

## H. Requirement traceability

| ID | Requirement summary | Class | Implemented in |
|---|---|---|---|
| FR-01 | Programming-specific chatbot | DOCUMENTED | `prompt_service.py` system prompt, WebSocket flow |
| FR-02 | Code/NL/multiline input | DOCUMENTED | `ChatInput.vue` |
| FR-03 | Programming-only restriction via prompt | DOCUMENTED | `prompt_service.py`, `test_prompt_service.py` |
| FR-04 | Markdown rendering | DOCUMENTED | `MarkdownContent.vue` (markdown-it) |
| FR-05 | Syntax highlighting | DOCUMENTED | `highlight.js` in markdown service |
| FR-06 | Sanitization | DOCUMENTED/RECOMMENDED | DOMPurify in `markdown.ts` |
| FR-07 | Session chat history | DOCUMENTED | Pinia `chatStore` |
| FR-08 | Send disabled while generating | DOCUMENTED | `ChatInput.vue` + store flag |
| FR-10 | PDF/TXT/MD upload | DOCUMENTED | `POST /upload` |
| FR-11 | 5 MiB size limit | DOCUMENTED/ASSUMPTION | `file_validation.py` |
| FR-12 | Reject unsupported formats | DOCUMENTED | `file_validation.py` |
| FR-13 | Deep validation, no execution | DOCUMENTED/RECOMMENDED | `file_validation.py`, `extraction_service.py` |
| FR-14 | No permanent storage | DOCUMENTED | in-memory bytes only |
| FR-15 | PDF extraction (PyMuPDF) | DOCUMENTED | `extraction_service.py` |
| FR-16 | TXT decode | DOCUMENTED | `extraction_service.py` |
| FR-17 | Markdown preservation | DOCUMENTED | `extraction_service.py` |
| FR-18 | 500/50 chunking | DOCUMENTED | `chunking_service.py` |
| FR-19 | Upload response fields | DOCUMENTED/RECOMMENDED | `upload.py` route |
| FR-20 | Error mapping | DOCUMENTED | `exceptions.py` + route handlers |
| FR-30–32 | Local embeddings, single model, normalized | DOCUMENTED | `embedding_service.py` |
| FR-33–34 | In-memory FAISS, CRUD ops | DOCUMENTED | `vector_service.py`, `vector_repository.py` |
| FR-35 | Session isolation | DOCUMENTED/ASSUMPTION | per-session index |
| FR-36–37 | Top-3 retrieval, no-doc fallback | DOCUMENTED | `retrieval_service.py` |
| FR-38 | 3,900-token RAG budget | DOCUMENTED | `token_utils.py`, `prompt_service.py` |
| FR-40–42 | Prompt structure, untrusted context, policy tests | DOCUMENTED/RECOMMENDED | `prompt_service.py` + tests |
| FR-50–53 | Groq, mock provider, streaming abstraction | DOCUMENTED/RECOMMENDED | `llm_service.py` + providers |
| FR-60–64 | WebSocket protocol & lifecycle | DOCUMENTED | `websocket/chat.py`, `services/chatSocket.ts` |
| FR-70–74 | Rate limits & error handling | DOCUMENTED | `llm_service.py`, `chat.py`, `ChatWindow` error UI |
| FR-80–84 | Sessions, entities, lifecycle, health | DOCUMENTED/RECOMMENDED | `session_service.py`, repos, `/health` |
| NFR-01…08 | Non-functional set | DOCUMENTED | cross-cutting (see §D) |

---

## F. Phase 4 / Phase 5 — Professional UI redesign + chat UX (implemented, unit-verified)

**Verification status legend:** Implemented = code present · Verified = automated tests executed · Browser visual QA = **NOT VERIFIED** in this environment (no browser automation; jsdom only). Dribbble/screenshot reference not inspectable (no image input); layout follows the written §4.3 description.

| ID | Requirement | Status | Notes |
|---|---|---|---|
| UI-01 | Four-panel professional layout: narrow icon rail + knowledge sidebar + main chat + collapsible context panel | Implemented / numeric-layout verified; visual NOT verified | `App.vue`, `IconRail.vue`, `Sidebar.vue`, `ChatWindow.vue`, `ContextPanel.vue`; no Vue Router; **lavender outer + dark `#211A2B` shell + light `#FFFFFF` workspace + `#FAF9FC` context + `#7653A5` purple**; Tailwind v4 `@theme` tokens |
| UI-02 | Nav rail only exposes working destinations; clear active state; accessible labels; no fake pages | Implemented / not browser-verified | Chat · Knowledge toggle · Context toggle · New session; no Sessions/Settings pages (not implemented) |
| UI-03 | Responsive desktop/tablet/mobile; sidebars→drawers; no horizontal overflow intent | Implemented / **not browser-verified** | `max-lg:`/`lg:` + drawer overlay; NOT visually verified |
| UI-04 | Knowledge sidebar: branding, collapse, drag-drop+browse upload, formats+size, progress, states (uploading/processing→indexed/failed), chunk count, delete, empty state | Implemented | existing `UploadPanel`/`DocumentList` preserved; indexed only after backend success; states keyed by filename (documented limitation) |
| UI-05 | Header separates backend vs WebSocket vs provider-init vs mock; new session; no WS→Groq conflation; no fabricated health | Implemented / verified | `chat.connection` vs `/status`; `providerInitialized`≠reachable |
| UI-06 | Context panel: conversation, knowledge, **retrieved sources (real, additive WS `sources` event; score real; absent⇒not grounded)**, provider/model safe, empty states; collapsible; no invented data | Implemented / verified | `ContextPanel.vue`; backend `sources_event`; `grounded` flag |
| UI-07 | Session create + delete + new conversation; in-memory only (no persistent history) | Implemented / verified (backend delete tested; unit) | `useSession.newSession/deleteCurrentSession`; `DELETE /sessions/{id}` |
| UI-08 | Design system tokens; reusable components; no duplicated styles; no fake controls | Implemented | Tailwind v4 `@theme`; `IconRail`/`ContextPanel`; `code-block` styles |
| P5-01 | Markdown headings/para/bold/italic/lists/tables/blockquote/inline/fenced; sanitized; no raw HTML | Verified | unchanged `markdown.ts`; `markdownContent.spec` |
| P5-02 | Syntax highlighting incl. C++/Python/JS/TS/Java/**C#**/SQL/HTML/CSS/Bash/JSON/YAML; language label; horizontal scroll; no layout break | Verified (render) | added `csharp`; existing `.hljs`; copy label separate from code |
| P5-03 | Copy code: exact code, success/failure feedback, no labels/line numbers, multiline; injected post-sanitization; no fake button | Verified | `MarkdownContent` + `navigator.clipboard`; `markdownContent.spec`; `DOMPurify FORBID button` + injected after sanitize |
| P5-04 | Streaming preserved; protocol + additive events; no dup; state reset; failed≠WS-error; subsequent success; no excessive autoscroll regression | Verified | `chatSocket`; existing + new tests |
| P5-05 | Generation vs connection states separated (waiting/generating/completed/failed/retrying) | Verified | per-message `MessageStatus`; `retryingId`; WS separate |
| P5-06 | Contextual error UX; exact messages; no raw tracebacks/secrets; retry where safe | Verified | `GENERIC_*`,`RATE_LIMIT_MESSAGE`,typed; `MessageItem` retry |
| P5-07 | Retry verified (original retained; no dup session/user/assistant; previous successful unchanged; disabled during generation; progress; retry-failure same message; can send another) | Verified | `retryMessage`; backend `retry`; tests |
| P5-08/P5-09 | RAG source presentation; no invented sources; not-grounded when none; retrieved vs general knowledge; no keyword filtering; programming-only retained | Verified | additive `sources`; `grounded`; `UNTRUSTED`; system prompt; tests + live |
| P5-10 | Programming-only incl. code-gen/debug/algorithms/system-design; polite decline general/weather/casual; prompt-level not adversarial-secure | Verified (live Groq) | system prompt; real smoke |

No RAG/architecture/retrieval changes; no new dependencies; no fake features; backend API + WS contracts preserved (**additive** `/status.model`, `sources` event, `ChatMessageIn.retry`, `LLMNetworkError`, retry).

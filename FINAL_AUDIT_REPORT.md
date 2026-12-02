# FINAL_AUDIT_REPORT.md — DevAssist Chatbot

**Audit date:** 2026-12-01
**Auditor role:** Independent Senior Software Architect / Security Engineer / QA Engineer / Requirements Auditor
**Basis:** Direct inspection of source code and independent execution of tests, probes and live checks. The previous implementation report was **not** relied upon for any finding.

---

## A. Executive assessment

The implementation is a complete, well-structured MVP. Backend (FastAPI) and frontend (Vue 3) satisfy the large majority of REQUIREMENTS.md, and the RAG pipeline is correct on every dimension measured (normalization, dimension, ordering, isolation, deletion, chunk boundaries, token budget, untrusted-content guard).

Independent execution (2026-12-01):

| Suite | Command | Result |
|---|---|---|
| Backend tests | `cd backend && ./.venv/bin/python -m pytest -q` | **170 passed** in 12.02s |
| Frontend tests | `cd frontend && npm run test` | **56 passed** (6 files) in 2.34s |
| Lint | `cd frontend && npm run lint` | **0 errors, 0 warnings** |
| Typecheck | `cd frontend && npm run typecheck` | **clean** |
| Production build | `cd frontend && npm run build` | **OK** — 139 modules, 326.28 kB JS (127.18 kB gzip) |
| Secret/artifact hygiene | `git status --short`, `git ls-files` scan | **clean** — no `.env`, `.venv`, `node_modules`, `*.faiss`, `uploads/` tracked |
| Dependency audit (frontend) | `npm audit` | production deps: **0 vulnerabilities**; dev-only moderate advisories (vitest/mocker, glob/minimatch) |
| Dependency audit (backend) | `pip-audit -r backend/requirements.txt` | production deps clean; **pytest 8.4.2** advisory (dev-only, fix 9.0.3); torch CPU wheel not on PyPI → not auditable |
| Live AC-16 restart check | kill/restart backend process | **verified**: old session → HTTP 404, upload → 404, WS → close 4404 |
| RAG quality probe (13 checks) | in-process probe, real model + real FAISS | **13/13 PASS** |
| Live protocol probes | 9 probes against running server | 7 PASS, **2 confirm defects** (see I/J) |

**No critical defects were found.** Six medium defects were confirmed by live/source evidence; all are corrected in the correction phase (§9) with regression tests. The product is assessed **READY WITH LIMITATIONS** (§L).

---

## B. Requirement compliance matrix

Legend: **PASS** = requirement met and verified · **PARTIAL** = met with a deviation (correction noted) · **FAIL** = not met · **NOT VERIFIED** = could not be verified in this environment.

### Product requirements

| ID | Requirement | Implementation location | Verification | Status | Evidence / correction |
|---|---|---|---|---|---|
| FR-01/FR-03 | Programming-only assistant | `backend/app/services/prompt_service.py` (`SYSTEM_PROMPT`) | unit tests `test_prompt_service.py` | **PASS** (prompt level) | Restriction text present in every constructed prompt; live-model behaviour NOT VERIFIED (no Groq credentials) — documented limitation |
| FR-02 | Vue 3 chat interface, Enter/Shift+Enter | `frontend/src/components/ChatInput.vue` | `chatInput.spec.ts` (9 tests) | **PASS** | Enter sends, Shift+Enter newline, IME-safe |
| FR-04 | Markdown rendering | `frontend/src/services/markdown.ts` | `markdown.spec.ts` | **PASS** | headings/lists/links/tables/code verified |
| FR-05 | Syntax highlighting | `frontend/src/services/markdown.ts` (hljs core + 17 languages) | `markdown.spec.ts` | **PASS** | `language-js` class asserted |
| FR-06 | DOMPurify sanitization | `markdown.ts` (`html:false` + DOMPurify) | `markdown.spec.ts`, `messageItem.spec.ts` | **PASS** | `<script>`, `<img onerror>`, `javascript:` URLs stripped (AC-14) |
| FR-07 | Chat history for browser session | `frontend/src/stores/chatStore.ts` | `chatStore.spec.ts` | **PASS** | in-memory; refresh clears (allowed by FR-07) |
| FR-08 | Send disabled while generating | `ChatInput.vue` (`:disabled`) | `chatInput.spec.ts` 4 tests | **PASS** (AC-13) | button + textarea disabled; submit guarded |
| FR-10 | Multipart `file` + `session_id` | `backend/app/api/routes/upload.py` | `test_upload_api.py` | **PASS** | live E2E upload ✓ |
| FR-11 | 5 MB limit | `app/utils/file_validation.py` (`validate_payload`) | unit boundary test + live 413 | **PASS** (AC-04) | exactly 5 MiB accepted, +1 rejected |
| FR-12 | `.pdf/.txt/.md` only | `file_validation.py` (`ALLOWED_EXTENSIONS`) | `test_file_validation.py` | **PASS** | 415 for others (live-verified) |
| FR-13 | Content validation | `file_validation.py` (`validate_content`) | `test_file_validation.py` 5 tests | **PASS** | PDF header sniff, NUL-byte, UTF-8 checks |
| FR-14 | No permanent storage | route reads ≤5 MiB+1 into memory; `file.close()` in `finally` | source review | **PASS** | Starlette temp spool is transient and closed (see D3 for a low finding) |
| FR-15 | PDF extraction, reading order, errors | `app/services/extraction_service.py` | `test_extraction.py` 4 tests | **PASS** | multi-page order asserted; malformed → 422 live |
| FR-16 | TXT UTF-8 decode errors reported | `extraction_service.py` + `validate_content` | `test_extraction.py` | **PASS** | invalid UTF-8 → typed error |
| FR-17 | Markdown preserved | `extraction_service.py` (raw passthrough) | `test_extraction.py` | **PASS** | fences/headings preserved |
| FR-18 | 500-char chunks, 50 overlap | `app/services/chunking_service.py` | `test_chunking.py` 10 tests + live probe | **PASS** (AC-05) | 950-char doc → exactly `[0:500]` + `[450:950]` |
| FR-19 | Upload response shape | `app/schemas/upload.py` | `test_upload_api.py` | **PASS** | `status/chunks_processed/filename/document_id` |
| FR-20 | Error status mapping | `app/core/exceptions.py` | live probes P3/P3c | **PASS** (corrected C1) | unknown session → 404 ✓, unsupported → 415 ✓, empty → 400 ✓, oversize → 413 ✓, malformed content → 422 ✓; malformed session_id was 422, requirement says 404 → **corrected to 404 (C1), regression-tested** |
| FR-30 | Local sentence-transformers | `app/services/embedding_service.py` | `test_embedding_service.py` (real model) | **PASS** | no paid embedding API anywhere |
| FR-31 | Model loaded once, dimension validated | `embedding_service.py` (module cache + `_expected_dimension`) | 11 tests + live probe | **PASS** | single instance; 384-dim asserted; norm probe `min=max=1.000000` |
| FR-32 | Same model for docs & queries | `EmbeddingService.embed_query` → `embed` | `test_embedding_service.py` consistency tests | **PASS** | identical-vector cosine = 1.0 asserted |
| FR-33 | FAISS CPU in-memory | `app/repositories/vector_repository.py` | source review + probe | **PASS** | one `IndexFlatIP` per session, no persistence |
| FR-34 | Add/search/remove/clear + id mapping | `vector_repository.py` | `test_vector_service.py` 11 tests | **PASS** | rebuild-on-remove keeps positions consistent |
| FR-35 | Session isolation | per-session index + `session_id` on every record | `test_vector_service.py`, `test_websocket_chat.py`, live probe | **PASS** (AC-07) | empty session retrieved 0 chunks; cross-session delete → 404 live |
| FR-36 | ≤3 chunks, relevance order, metadata | `app/services/retrieval_service.py` | live probe + tests | **PASS** (AC-07) | scores `[0.3821, 0.0593, 0.0593]` descending; top-1 = matching chunk |
| FR-37 | No documents → no context | `retrieval_service.py` | `test_prompt_service.py`, WS integration | **PASS** (AC-08) | non-RAG path tested live |
| FR-38 | Context budget 3900 tokens | `prompt_service._context_blocks` + `app/utils/token_utils.py` | `test_prompt_service.py` boundary tests | **PASS** (AC-09) | inclusion stops before budget exceeded; char-based estimator documented (A-06) |
| FR-40 | Prompt structure system → context → question | `prompt_service.build_messages` | `test_prompt_service.py` | **PASS** | 2-message structure asserted live (329 est. tokens) |
| FR-41 | Retrieved docs untrusted | `CONTEXT_HEADER/INSTRUCTIONS`, delimiters | `test_prompt_service.py` (injection tests) | **PASS** | guard + delimiters asserted live |
| FR-42 | Restriction tested against input categories | `test_prompt_service.py` | grep of test suite | **PASS** (corrected T1) | 7-category matrix (programming, algorithm, system-design, general, casual, mixed-topic, prompt-injection) asserting identical restriction + untrusted guard; **prompt-level only** — live-model refusal unverified |
| FR-50 | Groq via official SDK, model configurable | `app/services/llm_service.py` (`GroqLLMService`) | `test_llm_service.py` | **PASS** | `groq` imported only inside `llm_service.py`; model from `GROQ_MODEL` |
| FR-51 | Mock documented, **no silent fallback** | `create_llm_service` + `config.validate` | 4 fail-fast tests | **PASS** (AC-10 partially) | `groq` without key → `ConfigurationError`; unknown provider rejected. **App-startup-level test missing → added (T2)** |
| FR-52 | Provider abstraction, resources released | `llm_service.py` Protocol | source review | **PASS** (low note D4) | provider code isolated; client never explicitly closed (process exit closes it) |
| FR-53 | Token-by-token streaming | `stream()` async generators | `test_llm_service.py`, WS integration | **PASS** | mock + Groq paths both stream |
| FR-60–62 | WS protocol `/ws/chat` | `app/api/websocket/chat.py` | `test_websocket_chat.py` 15 tests | **PASS** | started/token/done/error shapes verified live |
| FR-63 | Terminal `done`/`error`; invalid sessions rejected at connect | `chat.py` | live probes P2/P9 | **PASS** (corrected C2) | connect-time rejection ✓ (4404 verified live); session deleted mid-connection → **terminal `error` event instead of close 1011**, regression-tested + re-probed live |
| FR-64 | Safe, necessary reconnection; no duplicates | `frontend/src/services/chatSocket.ts` | `chatSocket.spec.ts` 11 tests + source review | **PASS** (corrected C4) | no duplicate sends ✓, no stuck generating ✓; infinite accept-then-close reconnect loop fixed (fatal 4403/4404; budget resets only on a received server event), 4 regression tests |
| FR-70 | Rate-limit targets documented | `REQUIREMENTS.md` §E | doc review | **PASS** | documented targets only (Q-04 decision) |
| FR-71 | Detect 429, respect retry-after, bounded retries | `GroqLLMService` (pre-stream retry only) | `test_llm_service.py` (retry tests) | **PASS** | `max_retries=0` on SDK; ≤1 retry only with `retry-after` ≤10 s |
| FR-72 | Exact rate-limit message | `exceptions.RATE_LIMIT_MESSAGE` | unit + WS integration | **PASS** | `"Traffic is high. Please wait 10 seconds before asking again."` asserted verbatim |
| FR-73 | Full error coverage, informative messages | `exceptions.py` HTTP map + `chat.py` WS mapping | live probes | **PASS** (corrected C7) | all categories mapped ✓; oversized-but-valid WS message now gets specific "too long" message, regression-tested |
| FR-74 | No secrets to users/logs | `app/core/logging.py` redaction; `HealthResponse` | `test_sessions_api.py` (health secret scan) + E2E | **PASS** (low notes F3/F4) | health body clean; redaction covers messages, not tracebacks (low) |
| FR-80–83 | Transient UUID sessions, entities, no persistence | `models/`, `session_service.py`, `state.py` | `test_session_service.py` + live restart check | **PASS** (AC-16) | restart verified live: 404/404/4404 |
| FR-84 | `/health` no config/secrets | `app/api/routes/health.py` | integration test | **PASS** | `{"status":"ok"}` only |

### Non-functional requirements

| ID | Requirement | Status | Evidence |
|---|---|---|---|
| NFR-01 | Restrict origins | **PASS** (corrected C3) | HTTP CORS restricted to `ALLOWED_ORIGINS` ✓; WS Origin checked against same list; disallowed → accept-then-close 4403; missing Origin (non-browser) allowed; 3 tests + live re-probe |
| NFR-02 | No auth (explicitly out of scope) | PASS | no auth code anywhere; documented |
| NFR-03 | Modular, no dead code | **PASS** (corrected C8 + D-doc) | modular layout ✓; unused exports/methods removed (`apiBaseUrl`, `deleteSession`, `socketState`, `list_documents`, `get_chunks`); stale `useChatSocket.ts` reference fixed in docs; verified by lint/typecheck/full suites |
| NFR-04 | No event-loop blocking | PASS | extraction/chunking/embedding/FAISS/retrieval all run in `asyncio.to_thread`; Groq async client; model cached — no blocking call found on the loop |
| NFR-05 | Reliability, cleanup, terminal states, bounded memory | **PASS** (corrected C2/C4/C5; note K5) | terminal states guaranteed (C2), bounded reconnect (C4), shared lock (C5); session growth unbounded by design (documented Q-02, `DELETE /sessions` available) |
| NFR-06 | Tests + lint + typecheck + build pass | PASS | executed: 170 + 56 tests, lint/typecheck/build clean |
| NFR-07 | Dependency injection | PASS | `create_app(settings, llm_service=…)`; tests inject mocks |
| NFR-08 | Responsive UI, no fake/dead controls | PASS* | Tailwind `md:` breakpoints, all buttons wired (source review); *visual rendering NOT VERIFIED (no browser automation) |

### Acceptance criteria spot-checks

AC-01/02 setup docs ✓ · AC-03 upload+chat ✓ · AC-04 error mapping ✓ · AC-05 chunking exact ✓ · AC-06 embeddings 384/normalized ✓ · AC-07 FAISS top-3/isolation ✓ · AC-08 no-doc path ✓ · AC-09 prompt structure ✓ · AC-10 fail-fast PASS (test gap → **T2 added**) · AC-11 rate-limit message + bounded retry ✓ · AC-12 WS invalid session 4404 ✓ · AC-13 send disabled ✓ · AC-14 sanitization ✓ · AC-15 all commands pass ✓ (executed) · AC-16 restart clears ✓ PASS (verified live + automated test **T3 added**) · AC-17 git hygiene ✓.

---

## C. RAG quality findings

Independent probe (`/tmp/audit_rag_probe.py`, real model, real FAISS, fresh assertions) — **13/13 PASS**:

| Check | Result |
|---|---|
| Stored FAISS vectors unit-normalized | PASS — norms `min=1.000000 max=1.000000` (cosine via inner product valid) |
| Index dimension matches model | PASS — 384 |
| Top-k ≤ 3 | PASS — 3 |
| Scores descending | PASS — `[0.3821, 0.0593, 0.0593]` |
| Scores cosine-like ∈ [-1,1] | PASS |
| Top-1 relevance for topic query | PASS — "FAISS IndexFlatIP" chunk ranked first |
| 950-char doc boundaries | PASS — exactly `[0:500]` + `[450:950]` (50-char overlap) |
| Session isolation | PASS — empty session retrieved 0 chunks |
| Deletion removes chunks from retrieval | PASS — deleted document's text absent afterwards |
| Prompt ≤ 3900 est. tokens incl. context | PASS — 329 |
| Untrusted-content guard present | PASS — `CONTEXT_INSTRUCTIONS` in system prompt |
| Structure system → user | PASS |

Additional pipeline observations (not defects):

- **Embedding model consistency**: one cached `SentenceTransformer` per process; docs and queries share `embed()`; `normalize_embeddings=True` — confirmed by tests *and* probe.
- **No accidental cross-document retrieval**: retrieval is strictly session-scoped; within a session all documents are the user's own (top-k returns the least-relevant own chunk when fewer than 3 are relevant — spec says "at most 3", no relevance threshold specified; compliant).
- **Token budget**: chunk blocks (incl. per-chunk headers/markers) stop before exceeding 3900; the fixed guard-instruction text (~95 tokens) sits outside the budget — worst-case full context section ≈ 3995 < 4000 estimated tokens.
- **Estimator**: `ceil(len/4)` char-based (documented assumption A-06) — can under-count for CJK/emoji-heavy documents; acceptable for a programming assistant, documented limitation.
- **Untrusted content**: guard text precedes excerpts inside the system message; delimiters can be spoofed by a document containing `<<<END EXCERPT>>>`, but the guard explicitly instructs to ignore embedded instructions — residual prompt-injection risk is inherent and documented (FR-42 note).

---

## D. Backend findings

| # | Finding | Severity | Evidence | Disposition |
|---|---|---|---|---|
| D1 | `VectorRepository.search/count/has_session` read the FAISS index and metadata **without the lock** while `add/remove_document` mutate under `threading.Lock`. Uploads and retrieval both run in `asyncio.to_thread` → genuine concurrent add-vs-search on one `IndexFlatIP` (faiss releases the GIL in native code) → possible crash/corrupt results. | Medium | `vector_repository.py:93-110` (no `with self._lock` on reads) | **Fixed (C5)** — readers now take the lock; concurrency regression test added |
| D2 | `_handle_message` calls `session_service.add_message(...)` and sends `started` **outside** the guarded `try`. If the session is deleted while the WS is open, the next message closes the socket with **1011 and no terminal `error` event** — violates FR-63. | Medium | live probe P2: `delete=200 … close code=1011 (NO terminal event)` | **Fixed (C2)** — pre-stream steps moved under the terminal-event guard |
| D3 | The full multipart body is buffered (Starlette spool, >1 MB → temp file) during dependency parsing **before** the size check runs; no `Content-Length` early rejection. Oversized uploads are still rejected 413 and temp files cleaned (FR-11/FR-14 met), but a huge body consumes bandwidth/temp disk first. | Low | source review: FastAPI parses form before route body | Documented; recommendation: middleware `Content-Length` pre-check |
| D4 | No lifespan shutdown hook to close the Groq `AsyncGroq` client (FR-52 "release resources"). Single long-lived client; OS closes sockets at exit. | Low | `state.py` / `main.py` (no shutdown handler) | Documented |
| D5 | Session registry/history grow without bound (no TTL). | Low | `session_service.py`; explicitly decided in REQUIREMENTS Q-02 | Documented decision; `DELETE /sessions` provided |
| D6 | A valid JSON message exceeding 4000 chars receives the misleading error `"Invalid message format. Expected JSON: …"` (FR-73 wants informative messages). | Low | live probe P6 | **Fixed (C7)** |
| D7 | No event-loop blocking found. Extraction, chunking, embedding (incl. first model load), FAISS ops and retrieval all execute in worker threads; Groq uses the async SDK. | Info | source review of all routes/WS paths | — |
| D8 | On generation failure the user message remains in server history without an assistant reply (frontend shows an error bubble — consistent). | Info | `chat.py` flow | — |

---

## E. Frontend findings

| # | Finding | Severity | Evidence | Disposition |
|---|---|---|---|---|
| E1 | **Infinite reconnect loop**: `onopen` resets `reconnectAttempts = 0`, but a dead/invalid session is *accepted then closed* (4404) — every cycle resets the budget, so the "bounded 3 attempts" rule never bounds. After a backend restart the page hammers `/ws/chat` every ~500 ms forever; the user only sees a silent "Disconnected". Also, no recovery affordance exists after the budget is exhausted (refresh required, undiscoverable). | Medium | `chatSocket.ts:50-53` + accept-then-close server design; existing test never opens retry sockets, so it never catches this | **Fixed (C4)** — 4403/4404 now fatal with an actionable error; budget resets only on received server events (proven liveness); regression tests added |
| E2 | Upload statuses keyed by filename (same-name files collide) and success rows are never dismissible (sidebar accumulates until refresh). | Low | `chatStore.upsertUploadStatus`, `UploadPanel.vue` | Documented (cosmetic) |
| E3 | Unused exports: `apiBaseUrl`, `deleteSession` (`services/api.ts`), `socketState` (`chatSocket.ts`) — NFR-03 dead code. | Low | grep: zero references outside definitions/mocks | **Fixed (C8)** |
| E4 | Connection badge/status not `aria-live`; auto-focus on every new message can steal focus mid-scroll. | Low | `ChatWindow.vue`, `ChatInput.vue` | Documented (accessibility polish) |
| E5 | Duplicate-message handling verified sound: single `pendingMessageId`, `generating` guard, no resend-on-reconnect, tokens after completion ignored. | — | `chatStore.spec.ts`, `chatSocket.spec.ts` | No action |
| E6 | Loading/error states verified: connection badge, generating label, per-file upload status, `role="alert"` error banner with dismiss. | — | component specs + source review | No action |
| E7 | Markdown sanitization, highlighting and error/partial-content rendering verified by tests (AC-14). | — | `markdown.spec.ts`, `messageItem.spec.ts` | No action |
| E8 | Responsive layout implemented via Tailwind `md:` breakpoints (dual-pane desktop, stacked mobile). Visual result NOT VERIFIED (no browser automation). | Info | `App.vue`, `Sidebar.vue` | Documented |

---

## F. Security findings

| # | Finding | Severity | Evidence | Disposition |
|---|---|---|---|---|
| F1 | **WebSocket Origin not validated** — CORS does not apply to WS; any origin can complete the handshake (CSWSH). Practical exploitability is limited: session IDs are unguessable UUIDv4, the frontend keeps them only in memory, and CORS blocks reading `POST /sessions` cross-origin — but the handshake gap violates the intent of NFR-01 (origin restriction) and is trivial to close. | Medium | live probe P1: `Origin: https://evil.example` → accepted, `started` event received | **Fixed (C3)** — Origin checked against `ALLOWED_ORIGINS`; disallowed → accept-then-close **4403**; missing Origin (non-browser clients, tests) still accepted; tests added |
| F2 | Oversized body fully buffered before rejection (D3) — temp-disk/bandwidth amplification, no auth (NFR-02 makes anyone with port access able to POST anyway). | Low | source review | Documented; recommend `Content-Length` pre-check |
| F3 | Redaction filter rewrites `record.msg` only — formatted **tracebacks** (`exc_info`) bypass redaction. No current code path embeds a credential in an exception message (ConfigurationError text names the variable, never its value; Groq errors carry response bodies), so exposure requires a future regression. | Low | `logging.py` filter vs. formatter output | Documented (defense-in-depth recommendation) |
| F4 | Session IDs appear in uvicorn access logs (query string of `/ws/chat`). With no auth, the session ID *is* the capability — but the threat model is local single-user (NFR-02). | Low | uvicorn default access log format | Documented |
| F5 | **PDF extraction has no output-size cap** — a ≤5 MiB crafted PDF can amplify to very large extracted text (decompression bomb), causing memory/CPU spikes before the (caught) failure. | Low–Medium | `extraction_service._extract_pdf` joins all pages with no limit | **Fixed (C6)** — extracted text capped at 10 M chars (≈2× the largest possible text-file upload) → typed `ExtractionError` 422; test added |
| F6 | API key handling verified: backend-only (`.env` git-ignored, `.env.example` holds no secret), never logged (redaction + no key-valued messages), never exposed (`/health` scan passes, frontend bundle contains no key). | — | tests + E2E + bundle inspection | No action |
| F7 | File validation: path components stripped (`os.path.basename`), extension whitelist, header sniffing, NUL-byte/UTF-8 checks; uploaded bytes never executed or written to disk. | — | `test_file_validation.py` 16 tests | No action |
| F8 | Cross-session access: document deletion requires matching `session_id`; retrieval is session-scoped; WS bound to one session at connect. Live cross-session delete → 404. | — | probe P5 + tests | No action |
| F9 | Dependency scan: frontend production deps clean; backend production deps clean; **dev-only** advisories remain (vitest/mocker moderate — fix requires major upgrade; pytest 8.4.2 advisory, fix in 9.0.3); **torch CPU wheel not auditable via PyPI → NOT VERIFIED**. | Low | `npm audit`, `pip-audit` | Documented |

---

## G. Test coverage findings

**Executed independently — all green** (see §A table). No results were fabricated; every number above comes from a run performed on 2026-12-01.

**Are the tests meaningful?** Yes. They exercise real behavior, not mocks-of-mocks:

- Real FAISS indexes, real PyMuPDF parsing, **real sentence-transformers inference**, real chunking/prompt/token math, real WebSocket protocol through `TestClient`, real DOMPurify/highlight.js output. Only the **Groq SDK is mocked** (mandatory — no paid calls), with recorded prompts used to assert end-to-end message construction.
- Frontend tests drive the real Pinia store, real socket state machine (via a faithful `FakeWebSocket`), real components and real fetch contracts.
- Boundary cases are covered: exact 5 MiB accepted / +1 rejected, exact chunk boundaries, budget cutoff, rate-limit message verbatim, malformed payloads, cross-session isolation.

**Gaps identified (all closed in the correction phase):**

| Gap | Requirement | Test added |
|---|---|---|
| No input-category matrix for programming-only restriction (programming/algorithm/system-design/general/casual/mixed/injection) | FR-42 | **T1** — parametrized prompt tests |
| Fail-fast verified only at `create_llm_service`, not at **application startup** | AC-10 | **T2** — `create_app(groq, no key)` raises `ConfigurationError` |
| Restart-loses-data only verified manually (E2E script lives in `/tmp`, not in the repo) | AC-16 | **T3** — fresh app instance → old session 404 |
| `Settings.validate()` rules (provider, overlap, top-k, budget, size) untested | NFR-07/AC-10 | **T4** — config validation tests |
| No test for session deleted mid-connection (D2) | FR-63 | regression test for **C2** |
| No test for WS origin policy (F1) | NFR-01 | regression tests for **C3** |
| No test proving reconnect attempts stay bounded when the server accepts-then-closes (E1) | FR-64 | regression tests for **C4** |
| No concurrency test for the vector index (D1) | NFR-05 | threaded regression test for **C5** |
| No cap test for extracted text (F5) | FR-13/FR-15 | regression test for **C6** |
| Malformed-session status encoded as 422 (test enshrined the deviation from FR-20) | FR-20 | tests corrected for **C1** |

**Remaining coverage limits (documented, not defects):** live Groq streaming/429 behaviour is covered by a stubbed-SDK unit suite only (no credentials); browser-level E2E (real browser) not present — the `/tmp/devassist_e2e.py` HTTP/WS script is not committed to the repository (recommendation: commit it for reproducibility).

---

## H. Architecture deviations

| Deviation from a literal reading of the spec | Assessment |
|---|---|
| Added endpoints: `POST /sessions`, `DELETE /sessions/{id}`, `DELETE /documents/{id}`, `GET /health` | Additive, documented as assumptions (A-02, FR-84) — required for a usable session lifecycle; no auth added |
| WebSocket rejects invalid sessions **accept-then-close(4404)** instead of pre-accept close | Documented rationale: browsers surface pre-accept closes as opaque HTTP 403, hiding the code; close code verified live (4404) |
| `services/chatSocket.ts` instead of `composables/useChatSocket.ts` | Implementation detail; **stale filename appears in REQUIREMENTS.md §H and PLAN.md** → **corrected (D-doc)** |
| No Vue Router (single view) | Documented assumption; not required by any requirement |
| Frontend calls the backend directly (no Vite proxy) with `VITE_API_BASE_URL` | Documented; CORS restricted to `http://localhost:5173` |
| `.env.example` ships `LLM_PROVIDER=groq` while the code default is `mock` | Documented assumption A-08; `groq` without a key fails fast (no silent fallback) |
| Token budget enforced with a char-based estimator, not a real tokenizer | Documented assumption A-06; isolated in `token_utils.py` for later swap |
| Prompt contains only system + current question (no prior conversation turns) | **Matches FR-40's literal structure** (`system → RAG context → user question`); follow-up questions therefore lack prior-turn context. Changing this would alter the documented prompt structure → stakeholder decision, recorded as a limitation |
| `InvalidSessionError` returned 422 for malformed session IDs | **Deviation from FR-20 ("invalid/unknown session (404)")** → **corrected to 404 (C1)** |

---

## I. Critical issues

**None.** No defect prevents the MVP from meeting its core purpose: upload → chunk → embed → index → retrieve → prompt → stream, with session isolation, sanitization and error mapping all functioning.

---

## J. Medium-priority issues

All confirmed by live probe or direct source evidence, and all **corrected in §9 with regression tests**:

1. **J1 = FR-20 deviation** — malformed `session_id` returned 422; requirement says 404 (probe P3/P3b). → **C1**
2. **J2 = FR-63 violation** — session deleted mid-connection → close 1011, no terminal `error` event (probe P2). → **C2**
3. **J3 = NFR-01 gap (F1)** — WebSocket accepts any Origin (probe P1). → **C3**
4. **J4 = FR-64 violation (E1)** — infinite reconnect loop after server accept-then-close (budget reset on `onopen`). → **C4**
5. **J5 = reliability (D1)** — unlocked FAISS reads racing locked writes across worker threads. → **C5**
6. **J6 = resource safety (F5)** — no cap on PDF-extracted text (amplification risk). → **C6**

---

## K. Low-priority improvements (reported, not fixed)

- **K1** `Content-Length` early rejection for `/upload` before multipart buffering (F2/D3).
- **K2** Redact formatted tracebacks, not just record messages (F3).
- **K3** Exclude query strings (session IDs) from access logs, or document acceptance (F4).
- **K4** Lifespan shutdown hook closing the Groq client (D4).
- **K5** Upload-status UX: dismissible success rows; key by a unique id instead of filename (E2).
- **K6** `aria-live` on the connection status; reconsider auto-focus behaviour (E4).
- **K7** Commit the E2E script into the repo (e.g. `backend/tests/e2e/`) so AC-15/AC-16 evidence is reproducible.
- **K8** Declare `numpy` explicitly in `requirements.txt` (currently transitive-only), pin exact versions or generate a compiled lockfile (spec mentions lockfiles; npm has `package-lock.json`, pip has ranged constraints only).
- **K9** Upgrade dev dependencies for advisories (vitest major, pytest ≥9.0.3); torch CPU wheel could not be audited via PyPI (F9).
- **K10** Validate `GROQ_MODEL` is non-empty at startup (currently an empty model string would only fail at first request).
- **K11** Multi-turn conversation context in prompts — stakeholder decision (see §H); current behavior matches FR-40 literally.
- **K12** After reconnect budget exhaustion the UI requires a page refresh (mitigated by C4's actionable error message; a manual "Reconnect" button would be a UX feature, out of MVP scope).

---

## L. Final readiness assessment

### **READY WITH LIMITATIONS**

**Rationale:** every MVP-defining requirement is implemented and verified — including the six medium defects found by this audit, which were corrected with regression tests and re-verified (§9). The remaining limitations are documented, non-blocking, and mostly outside the auditor's authority to change:

1. **Live Groq path is unverified** (no credentials in this environment) — provider behaviour is covered by a stubbed-SDK suite; no silent fallback to mock exists (fail-fast verified).
2. **Programming-only behavior is prompt-level** — verified at prompt construction; actual model refusals require a live model (FR-42 documents the limitation of prompt-based enforcement).
3. **In-memory, no persistence by design** — restart clears all data (verified live); sessions have no TTL (documented decision Q-02).
4. **No server-side rate limiting by design** — 30 RPM/14.4 K TPM are documented targets; provider 429s are surfaced with the exact mandated message (Q-04).
5. **Char-based token estimator** — approximate by design, isolated for replacement (A-06).
6. **Visual/responsive rendering and browser-level E2E not verified** — no browser automation in this environment; component tests and build pass.
7. **Dev-only dependency advisories** remain (K9); production dependency surface is clean.

---

## Audit recovery summary

This task was resumed mid-way. At pause time the audit had **already completed evidence gathering (§B–§K above, plus 12 live probes and a 13-check RAG probe)** and had entered the correction phase: corrections **C1–C8** were applied to source, a draft `FINAL_AUDIT_REPORT.md` existed with **§9.1–§9.3 left as placeholders**, only the *tests-for-T1/T4/C6-unit* and *frontend C4* tests had been added, **no correction tests for C2/C3/C5/C7/T2/T3** yet existed, doc fix **D-doc** was not applied, and **no audit changes had been committed**.

On resume, actual state was re-established from disk (not assumed): `git status` (list of modified/untracked files), `git diff`, re-runs of both suites (backend **209** then **219**, frontend **60**) — applied fixes verified intact, nothing re-applied. Completed now:

- Added missing regression tests: **C2** (session deleted mid-connection → terminal error event), **C3** (WS origin 4403 / allowed / missing-origin), **C5** (threaded add+remove+search concurrency + no deadlock + final count), **C6** integration (over-cap extraction → 422 `extraction_failed`), **C7** (oversized message → specific message), **T2** (AC-10 `create_app` fail-fast), **T3** (AC-16 fresh app instance), plus frontend **C4** cases (accept-then-close bound, 4403/4404 fatal, budget reset on liveness event) — with `FakeWebSocket.simulateClose(code)`.
- Applied doc fixes **D-doc** (`useChatSocket.ts` → `services/chatSocket.ts` in `REQUIREMENTS.md` + `PLAN.md`) and updated `README.md` to document **4403** and WebSocket-origin enforcement (and corrected a stale "connection closes" claim — it stays open; also corrected README's WS-origin line).
- Re-ran full verification (§9.1): backend, frontend, lint, typecheck, production build, live **E2E 21/21**, original live probes re-run against the corrected running server, RAG probe re-run (13/13), `git diff --check`, secret scan.
- Completed §9.1–§9.3 below and committed (non-destructively).

## 9. Correction phase (applied after this report was drafted)

Six genuine defects (C1–C6), one message-quality defect (C7) and dead code (C8) were fixed; requirement-mandated test gaps (T1–T4) and one stale documentation reference (D-doc) were closed. Every correction carries a regression test. **Actual post-correction results are recorded in §9.1–§9.3 below.**

| ID | Correction | Files | Regression test |
|---|---|---|---|
| C1 | `InvalidSessionError` status 422 → **404** (FR-20) | `app/core/exceptions.py`, 2 integration tests updated | malformed session on upload + delete → 404 with `invalid_session_id` |
| C2 | WS: session-dependent pre-stream steps moved under the terminal-event guard → deleted session yields `{"status":"error"}` instead of close 1011 (FR-63) | `app/api/websocket/chat.py` | connect → delete session → send → expect `error` event |
| C3 | WS Origin validated against `ALLOWED_ORIGINS`; disallowed → accept-then-close **4403**; missing Origin still accepted (NFR-01) | `app/api/websocket/chat.py` | evil origin rejected; allowed origin works; no-origin works |
| C4 | Frontend: close codes 4403/4404 are **fatal** (no reconnect, actionable error); reconnect budget resets only on a **received server event**, never on bare `onopen` (FR-64) | `frontend/src/services/chatSocket.ts` | accept-then-close loop now stops after 3 attempts; 4404 → no retry + error message; budget reset on event |
| C5 | `VectorRepository` readers (`search/count/has_session`) take the same lock as writers (NFR-05) | `app/repositories/vector_repository.py` | threaded concurrent add/search smoke test |
| C6 | Extracted text capped at 10 M chars → typed 422 (FR-13/FR-15 resource safety) | `app/services/extraction_service.py` | over-cap extraction raises `ExtractionError` |
| C7 | Valid JSON but oversized WS message → specific "too long" error instead of misleading format hint (FR-73) | `app/api/websocket/chat.py` | 5000-char message → error event mentioning length |
| C8 | Removed unused exports/methods: `apiBaseUrl`, `deleteSession`, `socketState`, `list_documents`, `get_chunks` (NFR-03) | `frontend/src/services/api.ts`, `chatSocket.ts`, `backend/app/repositories/document_repository.py`, `tests/chatInput.spec.ts` mock | lint + typecheck + full suites green |
| T1 | FR-42 input-category matrix tests (7 categories) | `backend/tests/unit/test_prompt_service.py` | parametrized |
| T2 | AC-10 app-startup fail-fast test | `backend/tests/integration/test_sessions_api.py` (module-level) | `create_app(groq, no key)` raises; unknown provider raises; mock accepted |
| T3 | AC-16 automated restart test (fresh app instance) | `backend/tests/integration/test_sessions_api.py` | old session → 404 on new app |
| T4 | `Settings.validate()` rule tests | `backend/tests/unit/test_config.py` (new) | parametrized invalid configs raise |
| D-doc | Stale `useChatSocket.ts` reference → `services/chatSocket.ts` | `REQUIREMENTS.md`, `PLAN.md` | doc-only |

### 9.1 Post-correction test results (executed — nothing fabricated)

| Suite | Command | Before corrections | **After corrections (executed 2026-12-01)** |
|---|---|---|---|
| Backend | `cd backend && ./.venv/bin/python -m pytest -q` | 170 passed | **219 passed** in 18.56s (+49 new/updated) |
| Frontend tests | `cd frontend && npm run test` | 56 passed | **60 passed** (6 files, +4 new) in 3.31s |
| Lint | `cd frontend && npm run lint` | 0 issues | **0 errors / 0 warnings** |
| Typecheck | `cd frontend && npm run typecheck` | clean | **clean** |
| Production build | `cd frontend && npm run build` | 139 modules, 326.28 kB | **139 modules, 326.53 kB** (127.33 kB gzip), built in ~3.9s |
| Live E2E | `backend/.venv/bin/python /tmp/devassist_e2e.py` (live servers, mock provider, `http://localhost:5173` + `127.0.0.1:8000`) | 21/21 passed | **21 passed, 0 failed** — re-run after restarting the backend onto corrected code |
| RAG probe (13 checks, real model + real FAISS) | `/tmp/audit_rag_probe.py` | 13/13 PASS | **13/13 PASS** re-run post-correction (`audit_rag_probe_v2.py`, adapted for C8) |
| Original live probes | `/tmp/audit_ws_probes.py`, `/tmp/audit_probes.py`, restart check | defects confirmed | **re-run against corrected running server: all corrected** — P1→4403, P2→terminal error event, P3/P3b→404 `invalid_session_id`, P3c→404 `session_not_found`, P6→specific message, P8→unchanged, P9→4404 |
| `git diff --check` | `git diff --check` | — | **clean** (no whitespace errors) |
| Secret scan | `git ls-files` + grep for `gsk_…`; `.gitignore` check | clean | **clean** — no key-like strings, no `.env`/`.venv`/`node_modules`/artifacts tracked |
| Dependency audit | `npm audit`, `pip-audit` (one-off venv in `/tmp`, not added to the project) | prod clean; dev-only advisories | re-verified at baseline; unchanged by this phase (no dependency changes) |
| AC-16 restart (live) | kill PID + restart uvicorn, re-query old session | verified live + (now) automated | **still verified live**: 404 / 404 / WS 4404; plus **T3 automated test** |

Every correction is covered by a regression test (§9 table); no requirement previously passing regressed.

### 9.2 Defects remaining

None open from the correction list C1–C8 / findings J1–J6. **No critical issues** exist (§I). Remaining items are the documented low-priority improvements **K1–K12** (§K) and explicitly unverified limitations (§L), e.g. **live Groq integration remains unverified** (no credentials), **programming-only behaviour is prompt-level**, visual rendering/browser-E2E not verified, dev-only dependency advisories (not upgraded — that would be out-of-scope dependency churn).

### 9.3 Final git status

- Branch: `master`; no destructive git operations used.
- Pre-existing history preserved: `6556fbe`, `fcf59a7`, `88aff9c`.
- **One additional audit commit** (added on top; nothing rewritten). No secrets staged; `.env`, `.env.*`, `.venv`, `node_modules`, `dist`, caches ignored. Working tree clean after commit. `git diff --check` clean.
- Changed (corrections + regression tests + docs): `backend/app/core/exceptions.py`, `backend/app/api/websocket/chat.py`, `backend/app/repositories/vector_repository.py`, `backend/app/repositories/document_repository.py`, `backend/app/services/extraction_service.py`, `backend/tests/…` (+`unit/test_config.py`, +`unit/test_extraction.py`, `unit/test_vector_service.py`, `unit/test_prompt_service.py`, `integration/test_websocket_chat.py`, `integration/test_upload_api.py`, `integration/test_sessions_api.py` adjustments), `frontend/src/services/chatSocket.ts`, `frontend/src/services/api.ts`, `frontend/tests/…`, `REQUIREMENTS.md`, `PLAN.md`, `README.md`, and this `FINAL_AUDIT_REPORT.md`.

---

# Phase 4 / 5 / 6 / 7 — UI Redesign, Chat UX, Doc Sync, Final QA (executed)

**Scope preserved:** no architecture change; no RAG/retrieval change; no provider-factory/model change; no silent mock; no fake controls; no new deps; no commit; `.env` untouched/secrets safe; no docs updated with unverified claims.

## Current verification (executed now; distinct from earlier historical baseline 232/70)
- **Backend `pytest -q`: 232 passed.** **Frontend `npm run test`: 75 passed (8 files).** **lint clean; typecheck clean; production build OK** (Tailwind v4; no warnings). `git diff --check` clean.
- **Real Groq re-verified live** on current code (`provider=groq`, model `openai/gpt-oss-120b`, no key shown/logged, no mock): `/status` safe+`model`; programming question streamed + `done` + no-mock; app-error→real success same WS; **RAG** upload→`started→sources→streaming→done`, `grounded=true`, real source filename/chunk/excerpt/score, answer grounded; programming-only + RAG + `sources`; no secrets. Mocked-SDK tests are separate. **No real transient `llm_unavailable` forced.**
- **RAG unchanged + verified** (chunk500/50, embed384, FAISS, top3, budget, isolation, deletion, no stale, untrusted, grounding infra).

## Phase 4 — UI redesign (implemented; **browser visual QA NOT VERIFIED**, no browser tool/image input; Dribbble+screenshots not inspectable, written layout used)
4-panel `IconRail`+`Sidebar`+`ChatWindow`+`ContextPanel`; rail working actions only; collapsible/drawers; professional dark; design tokens; knowledge sidebar (drag-drop,browse,formats,5MiB,states,chunks,delete,empty); header status separation + new session; responsive intent. **NOT visually verified at 1440×900/768×1024/390×844.**

## Phase 5 — chat UX (verified via tests + real provider)
Markdown (sanitized, no raw HTML); **hljs + added C#**; language label; h-scroll; **copy-code exact + feedback, post-sanitize**; streaming preserved + additive `sources`; gen/connection separated; messages; **Retry verified**; **RAG sources real, not-grounded otherwise**; programming-only. No second retry; no persistent history.

## Phase 6 — documentation synchronized (after impl+verify)
- `REQUIREMENTS.md` +§F UI/P5 with accurate status + note browser-QA NOT VERIFIED.
- `PLAN.md` +update actual component structure, provider/WS/RAG/retry/state/layout/additive events; no invented components; stale name fixed.
- `README.md` professional: overview/features/stack/architecture/structure/prereqs/install/backend+frontend/Groq + explicit mock + `.env`(no secrets in `.env.example`)/run/**testing counts**/**known limitations** (no persistence/auth; prompt-level; real-Groq verified here + verify yours + mocked tests≠real; no browser QA)/**troubleshooting**; no contradictory provider default/model.
- `FINAL_AUDIT_REPORT.md` updated; historical preserved; current verified separated; no fabricated results.
- Cross-checked paths/endpoints/commands/config; no contradictions.

## Phase 7 — Final QA
Backend 232 + frontend 75 + lint/typecheck/build + `git diff --check`. **Real Groq** + **RAG** + **WS recovery/retry** verified. **Browser visual QA NOT VERIFIED**; **a11y review code-level** (semantic nav, aria-labels, keyboard, focus, live retry progress; contrast NOT measured); **no dead code/deps added**; **secret hygiene + `.env` + `.env.example` + `.gitignore` + no tracked/log/frontend secrets**; **nothing committed/pushed**.

## Known limitations
No browser visual verification; a11y contrast/live not measured; upload-status filename keying; no token counts shown; `provider_initialized`≠reachable; prompt-level programming-only; no persistent history; no auth; no real transient-Groq forcing; `/v1/models` external origin documented earlier.

## Final readiness
**READY WITH LIMITATIONS** — functional, professionally redesigned, real-Groq + RAG + WS + retry verified, docs synchronized, tests green; only explicitly-listed unverified items remain (notably browser visual QA + per-user live re-verification).

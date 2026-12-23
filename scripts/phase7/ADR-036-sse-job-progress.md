# ADR-036 — Server-Sent Events (SSE) for Job Progress

**Status:** `PROPOSED` (P7-S4, P08, CHG-0531) — **closes the `ADR-015` TBD** (`docs/transversal/technical_architecture/technology_choices.md` §ADR-015).  
**Provenance & Normative Force:** `DERIVED` / `PROPOSED` / `TARGET` (from `FROM PDF §9 P.7` operational responsiveness, `NFR-002` latency target, `OWNER INSTRUCTION CHG-0471` first visible content ≤ 7 s warm on corpus B with SSE, and `frontend_architecture.md §13, §27`).  
**Scope boundary:** Zero backend change in P08. This ADR defines the transport contract implemented on the frontend in P08 (`src/shared/api/progress.ts`, polling active now, SSE ready behind one switch) and specifies the exact server work for **P08b** (after P07).

---

## 1. Context

- Multimodal RAG turns combine retrieval, reranking, optional image analysis, VLM generation, and citation verification. On the project hardware (RTX 3070 Laptop 8 GB VRAM), P7-S2 P02c measured a warm full-answer P50 of **10.63 s** on corpus B (`n = 10`, P95 12.66 s) and **17.27 s** on the 17-document qualification store (`n = 99`) (`LIMITATIONS.md`, CHG-0470..0477).
- Owner decision `CHG-0471` redefined the P08 latency target to: **time to first visible content ≤ 7 s with SSE** (warm, corpus B, `n ≥ 10`), while continuing to measure and publish full-answer P50/P95.
- Today, the frontend polls `GET /api/v1/jobs/{jid}?include_result=false` every 1.25 s and then `GET /api/v1/conversations/{cid}/turns/{tid}`. Polling only exposes coarse job statuses (`QUEUED`, `RUNNING`, `CANCELLING`, `COMPLETE`, `FAILED`, `CANCELLED`), adding up to ~2.3 s of display/poll overhead (`LIMITATIONS.md`, CHG-0469) and preventing honest per-stage feedback.
- `ADR-015` previously listed SSE as `TBD / EVALUATE` and rejected WebSockets as unjustified for unidirectional server-to-client progress.

---

## 2. Decision (`PROPOSED`)

Adopt **Server-Sent Events (`text/event-stream`)** over standard HTTP/1.1 or HTTP/2 through the FastAPI API Gateway as the unidirectional progress transport for asynchronous documentary jobs, behind a transport-agnostic frontend interface `JobProgressTransport` (`src/shared/api/progress.ts`).

### 2.1 Transport Architecture
- **Active in P08:** `PollingJobProgressTransport` (calls existing `GET /api/v1/jobs/{jid}?include_result=false` — zero backend diff).
- **Ready in P08, activated in P08b:** `SseJobProgressTransport` using browser `EventSource(url, { withCredentials: true })` against `GET /api/v1/jobs/{job_id}/events`.
- **Automatic fallback:** If `EventSource` is unavailable or fails before terminal completion (e.g., proxy strips streaming), the client falls back cleanly to `PollingJobProgressTransport` without losing the turn.

### 2.2 Honest Stage Taxonomy (No Fake Percentages)
In accordance with `ux_rules.md §6` and `frontend_architecture.md §27`, progress events report only real backend stages and **never** emit synthetic percentages:

| Stage (`stage`) | Backend meaning | Honest FR label (UI i18n) |
| :--- | :--- | :--- |
| `queued` | Job accepted, waiting for admission / readiness | `En file d’attente…` |
| `running` | Generic active execution (polling fallback) | `Traitement en cours…` |
| `retrieving` | Hybrid text/visual retrieval in authorized manuals | `Recherche dans les manuels autorisés…` |
| `reranking` | Cross-encoder reranking of retrieved passages | `Classement des passages pertinents…` |
| `analyzing_image` | Visual analysis / OCR of attached photograph | `Analyse visuelle de la photographie…` |
| `generating` | VLM response generation | `Rédaction de la réponse sourcée…` |
| `verifying` | Citation grounding & format verification | `Vérification des citations et références…` |
| `cancelling` | Cooperative cancellation requested | `Annulation en cours…` |
| `complete` | Terminal: verified result ready to load via `GET /turns/{tid}` | `Réponse vérifiée disponible.` |
| `failed` | Terminal: execution error with fixed error code | `Traitement interrompu.` |
| `cancelled` | Terminal: execution cancelled | `Demande annulée.` |

### 2.3 Security & Governance Invariants
1. **Authentication & authorization:** `GET /api/v1/jobs/{job_id}/events` uses the exact same session cookie (`HttpOnly`, `SameSite=Lax`) or Bearer token, `guard(current)`, and HMAC actor ownership check as `GET /api/v1/jobs/{job_id}`. Foreign or expired `job_id` fails closed with `403 ACCESS_DENIED`.
2. **No unverified claims streamed as final truth:** Stage events carry only stage names, timestamps, and fixed error codes — never raw secrets, raw document text, or unverified claims presented as verified facts. Any streamed preview text in P08b must be clearly distinguished from the final verified answer returned after reference verification (`FROM PDF §4.2, §8`).
3. **CSP compatibility:** `WEB_CSP` (`default-src 'self'`) already allows same-origin `EventSource` connections (`connect-src` inherits `default-src 'self'`). No CSP relaxation is required.
4. **No browser storage:** Neither transport writes to `localStorage`, `sessionStorage`, or `IndexedDB`.

---

## 3. Alternatives Considered

1. **Keep polling only:** Rejected for target latency — polling adds ~1.25–2.3 s display lag and cannot deliver sub-7 s first visible content or real stage transitions. Retained as automatic fallback and P08 active implementation.
2. **WebSockets:** Rejected (`ADR-015` confirmed) — bidirectional stateful sockets add reverse-proxy and lifecycle complexity unjustified for request-response turns with server-to-client progress. (Real-time live video `EXT-INT-010` remains a separate future media transport concern, `ADR-031`.)
3. **HTTP Chunked NDJSON via `fetch` ReadableStream:** Viable alternative, but native `EventSource` provides standard `Last-Event-ID` reconnection, zero custom framing parser, and clean same-origin cookie auth under `WEB_CSP`.

---

## 4. Exact Backend Work Required in P08b (After P07)

Zero backend files are modified in P08. To activate SSE and complete frontend-backend parity, **P08b** must add:

1. **SSE Job Progress Route (`src/maintidoc/security/api.py`, `src/maintidoc/security/jobs.py`):**
   - `GET /api/v1/jobs/{jid}/events` returning `StreamingResponse(..., media_type="text/event-stream")` with headers `Cache-Control: no-cache`, `X-Accel-Buffering: no`.
   - Enforce `guard(current)`, actor/expiry ownership (`Jobs.record`), periodic re-check while stream is open, and `GovernedHTTP` audit row.
   - Emit SSE frames (`event: stage`, `data: {"job_id": "...", "status": "RUNNING", "stage": "retrieving", "ts": ...}`) plus terminal events (`complete`, `failed`, `cancelled`) and keep-alive comments (`: keepalive\n\n`) every 15 s.
   - Optionally expose the current `stage` field on `GET /api/v1/jobs/{jid}?include_result=false` for polling fallback parity.
   - Optional verified first-content event or early stage/progress event to qualify the `CHG-0471` target (first visible content ≤ 7 s warm, corpus B, `n ≥ 10`).
2. **Evidence Bounding Boxes & Document Page Count (`src/maintidoc/security/documents.py`, `api.py`):**
   - Include optional `element_id`, `bbox` (`[x0, y0, x1, y1]` normalized 0..1 or page coordinates with `page_width`/`page_height`) in `public_result()` evidence items when available in the stored element metadata.
   - Include `page_count` in `GET /api/v1/documents` entries so the document viewer knows the upper page bound without probing.
3. **FastAPI SPA History Fallback (`src/maintidoc/security/api.py`):**
   - Serve `frontend/dist/index.html` with `WEB_CSP` for `/login` and `/app/{path:path}` (excluding `/api/*`, `/auth/*`, `/assets/*`), enabling a 1-line switch in `src/app/router/AppRouter.tsx` from `HashRouter` to `BrowserRouter`.
4. **Optional Global Read Routes for Direct Deep-Links (`src/maintidoc/security/api.py`, `tickets.py`):**
   - `GET /api/v1/equipment` returning the caller's read-authorized equipment list (currently only `GET /api/v1/ticket-equipment` exists, which requires creation permission).
   - `GET /api/v1/tickets/{ticket_id}` (or `?equipment_id=` optional) to resolve `/app/tickets/:id` directly on cold navigation without selecting an equipment first.

---

## 5. Consequences

- **Positive:** Frontend components are already decoupled behind `JobProgressTransport`; activating SSE in P08b requires changing only one configuration flag and zero UI refactors.
- **Limits:** Until P08b is implemented and benchmarked live, the `CHG-0471` ≤ 7 s first-visible-content target is **not measured or claimed** in P08.

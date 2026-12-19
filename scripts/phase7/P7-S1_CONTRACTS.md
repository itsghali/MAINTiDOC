# P7-S1 — Conversation, Turn, and Channel-Neutral Facade Contracts

**Status:** `P7-S1` (`feat/p7-s1-app`, `CHG-0342`)  
**Security baseline:** [S7_P7_SECURITY_CONTRACT.md](../phase5/S7_P7_SECURITY_CONTRACT.md)  
**Scope:** Text and photo in the shared Web + Windows Desktop (Tauri 2) app. Telegram, voice, avatar, and live video (`EXT-INT-010`) are deferred to later sprints; their channel slots and multi-image turn references are reserved in these contracts without enabling unimplemented channels.

---

## 1. Separation from `SessionStore`

- `SessionStore` (`src/maintidoc/assistant/sessions.py`, `sessions.sqlite`) stores single-turn LangGraph execution checkpoints, pauses, and receipts.
- **Invariant:** `ConversationStore` (`conversations.sqlite3`) is **completely separate** from `SessionStore`. Existing `SessionStore` tables, checkpoints, and historical `data/phase*/` or Streamlit archives are **never rewritten, migrated, or mutated** by conversation operations.
- A `Conversation` only stores opaque `session_id` references (`session_refs`) and verified citation `source_sha256` references (`source_refs`).

---

## 2. Core Data Contracts (Pydantic `strict=True, extra='forbid'`)

### 2.1 `Conversation`
- `conversation_id`: server-generated 32-hex opaque ID (`^[0-9a-f]{32}$`). **IDs carry no rights.**
- `title`: optional minimized label (`<= 120` chars), never raw secrets or unredacted PII.
- `revision`: monotonically increasing integer (`>= 0`) incremented on turn creation, state transition, or metadata update.
- `turns`: ordered list of `Turn` objects (`sequence` `1..N`).
- `session_refs`: ordered unique list of 32-hex `session_id` references to `SessionStore` runs.
- `source_refs`: ordered unique list of 64-hex `source_sha256` references from authorized citations.
- `created_at`, `updated_at`, `expires_at`: UTC unix timestamps bounded by `Policy.retention_seconds`.

### 2.2 `Turn`
- `turn_id`: server-generated 32-hex opaque ID (`^[0-9a-f]{32}$`).
- `sequence`: 1-based ordinal position inside the conversation.
- `request_id`: client-supplied idempotency/deduplication token (`^[A-Za-z0-9_.-]{8,64}$`).
  - Re-submitting `(conversation_id, request_id)` with identical `(channel, question, photo_id)` returns the existing turn (`deduplicated=true`) without creating a second job or double-charging quotas.
  - Re-using `request_id` in the same conversation with a different payload fails with `409 CONVERSATION_CONFLICT`.
- `channel`: `'web' | 'desktop_tauri' | 'telegram' | 'voice' | 'avatar' | 'live_video'`.
  - In `P7-S1`, only `'web'` and `'desktop_tauri'` are enabled at runtime; deferred channels fail closed with `422 INVALID_ARGUMENTS`.
- `question`: minimized user question (`1..2000` chars).
- `transient_image_refs`: list of `TransientImageRef(photo_id, photo_sha256, transient=True)` bound to the current owner in `Photos` (0 or 1 in `P7-S1`; list structure reserved for multi-frame video turns later).
- `state`: `'queued' | 'running' | 'cancelling' | 'complete' | 'failed' | 'cancelled'`.
- `job_id`: optional 32-hex job ID when running asynchronously via `Jobs`.
- `session_id`: optional 32-hex `SessionStore` run ID when `state == 'complete'`.
- `error`: optional fixed error code (`ACCESS_DENIED`, `EXECUTION_CANCELLED`, `RESOURCE_LIMIT`, etc.).
- `verified_answer`: optional `VerifiedAnswer` matching `public_result(result)` (`session_id`, `answer`, `evidence`, `budget`, optional `calculation`, `partial_answer`, `retrieval_degraded`).
- `ticket_preview`: optional read-only `TicketPreview` (`read_only=True`, `demo_fictional=True`). No remote ticket creation or approval token is exposed in `P7-S1`.

---

## 3. Channel-Neutral Application Facade (`ConversationFacade`)

`ConversationFacade` (`src/maintidoc/security/conversations.py`) wraps:
1. `Documentary.scoped(identity, guard)` (identity, group ACL, `authority_file` stamp, erasure check).
2. `ask_workflow` / `Jobs.submit` / `Jobs.view` / `Jobs.cancel` (budgeted execution, `ContentGuard` minimization and inspection, cooperative cancellation).
3. `public_result` / `Documentary.load` (re-authorization on read).
4. `MCPReads` (read-only maintenance history and open tickets).

### Mandatory Security Rules
1. **No rights in IDs:** `conversation_id`, `turn_id`, `job_id`, `session_id`, `photo_id`, and `source_sha256` are validated against the HMAC-keyed current `identity.subject` and current group/authority policy. Foreign or expired IDs fail closed with `403 ACCESS_DENIED`.
2. **Re-authorization on every read:** `get_conversation` does **not** trust cached answer text if the underlying `SessionStore` run is revoked or inaccessible; every completed turn with a `session_id` is re-authorized through `Documentary.load(scoped_app, session_id)` against current rights and `authority_file`. If access was revoked, `verified_answer` is withheld (`None`) and `error = 'ACCESS_DENIED'`.
3. **No client business logic:** Clients receive only `public_result`-scoped verified claims/evidence, allowed clarifications/abstentions, and read-only previews.
4. **Encryption & privacy lifecycle:** `ConversationStore` encrypts payloads with `StorageCodec` (`MultiFernet`), separates HMAC owner keys (`conversation-owner:`), sets `PRAGMA secure_delete=ON`, and is covered by `privacy.purge_runtime`, `export_subject_data`, and `erase_subject_data`.

---

## 4. HTTP Routes (`/api/v1/conversations`)

All routes require authenticated session (`maintidoc_session` cookie or Bearer token), pass `guard(current)`, and all mutations enforce `csrf_check` (`Origin` + `X-CSRF-Token`) in cookie mode:
- `POST /api/v1/conversations` → create conversation (`201`).
- `GET /api/v1/conversations` → list caller's active non-expired conversations (`200`).
- `GET /api/v1/conversations/{conversation_id}` → load conversation with ordered turns & re-authorized verified answers (`200`).
- `POST /api/v1/conversations/{conversation_id}/turns` → submit turn (`202` queued/sync-created, `200` when deduplicated via `request_id`, `409` on conflicting `request_id`).
- `POST /api/v1/conversations/{conversation_id}/turns/{turn_id}/cancel` → cooperative cancellation of an active turn (`200`).

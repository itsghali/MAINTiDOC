# P7-S3 — HTTP ticket flow contracts

**Status:** `P7-S3` closed by the owner with recorded limits (CHG-0504). Backend (P03, commit `851c345`) accepted by the owner with limits (CHG-0483). ADR-034 accepted (CHG-0500). React UI, draft expiry and privacy coverage (P04, CHG-0501..0503): accepted (CHG-0504).
**Requirement:** *FROM PDF §6 p.4-5 / MANDATORY*: before any creation the user views and approves the exact ticket content; the approval is bound to the user and to that content; any change requires a new validation; an idempotency key prevents duplicates; the MCP server checks authorization on every call.
**Data:** fictional users, equipment and tickets only.

## 1. Enabling the routes

Ticket routes exist only when `MAINTIDOC_TICKET_DATABASE` points to a database created by:

```powershell
$env:PYTHONPATH='src'; .venv\Scripts\python.exe -m maintidoc.maintenance.ticket_demo --database <new file> --user demo-tech
```

- `--user` is the `maintenance_user` of the authority file (repeatable). The command refuses an existing file.
- When set, this database serves **both** MCP reads and creation; `MAINTIDOC_MCP_DATABASE` stays configured but is not opened.
- Startup checks the file read-only and fails if it is absent, is an S1–S4 database or was created before draft expiry (P03): create a new one. The old databases are never opened read-write.
- Unset: the ticket routes answer 404, reads behave as before.
- Only the governed web factory (`maintidoc.security.web:from_environment`) supports the switch; the ungoverned `api:from_environment` refuses to start with it.

| Equipment ID | Family | Open ticket at start |
| --- | --- | --- |
| `SAN-LAB-2000` | SAN-2000 | `DEMO-SAN-T1` |
| `DEMO-GAZ-001` | Searchline Excel | `DEMO-GAZ-T1` |
| `DEMO-GAZ-002` | Searchline Excel | none |

`DEMO-E1` and `DEMO-EMPTY` come from the base demo initializer. For these two, creation and reads are granted to `demo-tech` only.

## 2. Common rules

- Authentication: session cookie or bearer token, as on the other `/api/v1` routes.
- Mutations with a session cookie need `Origin` (the configured origin) and `X-CSRF-Token` (from `GET /auth/session`), otherwise `403 ACCESS_DENIED`.
- Each call uses 1 unit of the per-user `mcp` quota (default 60 per hour), including replays and draft reads; `GET /api/v1/ticket-equipment` uses none. Exhausted: `429 USER_QUOTA_EXCEEDED`, nothing is executed.
- JSON bodies are strict: unknown fields or wrong types give `422 INVALID_ARGUMENTS`. The existing envelope limit applies: a body over 8192 bytes gives `413 BODY_TOO_LARGE`.
- A draft belongs to the subject, `maintenance_user` and groups that created it. Every call re-checks them and the current MCP permission.
- The approval token is never sent to the client.
- **Expiry:** a draft lives for the governance retention (`retention_seconds`, default 3600 s) from its creation; an edit does not extend it. Then every route answers `404 DRAFT_NOT_FOUND` and the periodic purge deletes it. This also ends the HTTP replay of a created draft; the ticket itself stays.
- **Audit:** each call that reaches a route writes one metadata row (since P7-S4, CHG-0521, a request refused before any route, such as a 413 body, writes one `refused` row without subject, address or content), `maintenance` with the response status. A mutation that completed but whose response is then refused (account revoked meanwhile) has a second row with the success status, so the effect stays visible.

## 3. Schemas

```text
TicketPayload  { equipment_id: ^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$, title: 1..250, description: 1..4000 }   (title/description not blank)
Preview        { draft_id: 32 hex, revision: int, ticket: TicketPayload, content_sha256: 64 hex, authority_epoch: int }
CreationResult { equipment_id, demo_fictional: true, ticket: { ticket_id, title, description, status: "open"|"in_progress" }, replayed: bool }
EquipmentList  { equipment: EquipmentId[] }
TicketsResult  { equipment_id, demo_fictional: true, tickets: Ticket[] (max 100) }
Error          { error: { code: string } }
```

## 4. Routes

| Method and path | Body | Success |
| --- | --- | --- |
| `POST /api/v1/ticket-drafts` | `{equipment_id, title, description}` **or** `{equipment_id, source_turn_id}` | `201 Preview` |
| `GET /api/v1/ticket-drafts/{draft_id}` | — | `200 Preview` |
| `PUT /api/v1/ticket-drafts/{draft_id}` | `{expected_revision, ticket: TicketPayload}` | `200 Preview` (revision + 1, earlier approvals revoked) |
| `POST /api/v1/ticket-drafts/{draft_id}/approve` | `{displayed: Preview, confirmed: true}` | `200 CreationResult` |
| `DELETE /api/v1/ticket-drafts/{draft_id}` | — | `200 {draft_id, revoked: true}` |
| `GET /api/v1/tickets?equipment_id=…` | — | `200 TicketsResult` |
| `GET /api/v1/ticket-equipment` | — | `200 EquipmentList`: equipment on which the caller may create a ticket |

- **`source_turn_id`:** the server builds title and description from the verified claims of the caller's own completed turn (`prompts/ticket_draft_v1.yaml`, deterministic). Sending `title` or `description` with it gives 422, so client text cannot pass for verified text. The user can edit the draft afterwards with `PUT`. The turn is searched in the caller's 50 most recent conversations.
- **Source rights:** for such a draft, every `GET`, `PUT` and `approve` (replay included) re-authorizes the source turn. If a document right was revoked, or the conversation has expired (governance retention), the answer is `403 ACCESS_DENIED`; only `DELETE` still works. This also applies after an edit.
- **`displayed`:** send back the exact `Preview` shown to the user. Any difference from the current draft gives `409 DRAFT_CONFLICT`: call `GET`, show the new preview, ask again.
- **`PUT`** cannot change `equipment_id` (422): delete the draft and create another.
- **Replay:** the same approval after creation returns the same ticket with `replayed: true`. Two simultaneous approvals create one ticket.
- **`409 DRAFT_BUSY`:** another change on the same draft is still running after 5 s. The preview is still valid: retry the same call.
- **`409 TICKET_LIMIT_REACHED`:** the equipment already has 100 open tickets, the maximum that one read can return.
- **401 or 403 on approve:** if the account is revoked or the token expires during the creation, the receipt is withheld although the ticket exists. The audit then has both the 200 of the creation and the refusal.
- **503 on approve:** the outcome can be uncertain (response lost after the commit). Send the same approval again: it returns the existing ticket or creates it once.
- **Rights changed after creation:** `authority_epoch` moves, so the old preview gives 409. `GET` the draft and approve the fresh preview to get the receipt.
- **`DELETE`** is final: the draft then answers 404 on every route. A draft already created answers 409.

## 5. Error codes

| HTTP | Codes |
| --- | --- |
| 401 | `AUTHENTICATION_REQUIRED` |
| 403 | `ACCESS_DENIED` (right, group or source document revoked, CSRF, turn unknown, expired or owned by another user) |
| 404 | `DRAFT_NOT_FOUND` (unknown, deleted or another user's draft), `EQUIPMENT_NOT_FOUND` |
| 409 | `DRAFT_CONFLICT`, `DRAFT_BUSY`, `APPROVAL_INVALID`, `SOURCE_TURN_NOT_VERIFIED`, `TICKET_LIMIT_REACHED` |
| 410 | `APPROVAL_EXPIRED` |
| 413 | `BODY_TOO_LARGE` (request over 8192 bytes, or draft whose approve body would be) |
| 422 | `INVALID_ARGUMENTS` (also control, bidi or other invisible characters in the text), `UNTRUSTED_DATA` (injection pattern), `SENSITIVE_DATA` (e-mail, phone, secret) |
| 428 | `APPROVAL_REQUIRED` (`confirmed` absent or false) |
| 429 | `USER_QUOTA_EXCEEDED` |
| 503 | `STORAGE_UNAVAILABLE`, `STORAGE_INVALID`, `MAINTENANCE_UNAVAILABLE`, other unavailable services |

An equipment the user has no right on answers `403`, whether or not it exists.

`GET /api/v1/tickets` reuses the existing MCP read: every failure other than `ACCESS_DENIED` is `503 MAINTENANCE_UNAVAILABLE`.

## 6. ADR-034 — HTTP approval binding (ACCEPTED, CHG-0500)

- **Decision:** `approve` checks the displayed preview, obtains the approval token from `CreationService` and calls MCP `create_ticket` in the same request. The token is a local variable: never returned, logged or stored in clear (only its SHA-256 is stored, as in ADR-027).
- **Why:** *FROM PDF §6 p.5* binds approval to the user and the exact content. A token held by a browser could be stolen or reused; the client only needs to prove what was displayed.
- **Binding:** HMAC of the subject, `maintenance_user`, groups, draft revision, content hash and authority epoch. The draft ID is the idempotency key.
- **Failure:** if the MCP call fails, the approval is revoked and the client can approve again.
- **Alternative rejected:** return the token and add a separate create route: more exposure, no benefit for this UI.

## 7. Limits

- Fictional demo database, SQLite. Since P7-S4 (CHG-0520) the title and description of a draft are encrypted like the sessions; a draft written in clear before is refused. The P5-S5 purge, export and erase functions cover drafts, approvals and receipts (`secure_delete` on). A created ticket is kept: it holds the approved text and no subject identifier.
- A draft built from an answer is also refused (403) once its source conversation has expired, which can be earlier than the draft's own expiry.
- The UI keeps a draft in memory only. After a page reload the draft is no longer shown; it stays on the server until it expires, and the user can propose a new one.
- A draft is refused with 413 when its approve body (compact UTF-8 JSON, as `JSON.stringify` sends it) would exceed the 8192-byte limit. This can happen below 4000 characters with many accents. A client that escapes accents (`\u00e9`) can still get 413 on approve.
- A stalled MCP process still occupies HTTP slots: one user can hold several with drafts of their own. The 5 s lock wait only shortens this.
- The 100-ticket check is not atomic across different drafts: simultaneous approvals at the limit can exceed it.
- If the API process is killed during `approve`, the approval is not revoked before its 300 s expiry; the MCP child may still commit the approved content.
- Role rules, decided by the owner in P7-S4 (CHG-0521): `technicien` and `responsable_maintenance` may both approve, each only their own drafts and only if the MCP permission allows it.

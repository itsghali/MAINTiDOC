# P7-S4 — Security operations (P07)

> Branch `feat/p7-s4-security-ops`, CHG-0520..0529. Status: **Awaiting Validation**.
> Scope: the local, single-host product with fictitious users and tickets. This is **not** a certification and does not qualify any network exposure. Contract followed: `scripts/phase5/S7_P7_SECURITY_CONTRACT.md` (branch `feat/p5-s7-qualification`).

## 1. Owner decisions (2026-12-23)

| Subject | Decision |
|---|---|
| Roles | `technicien` and `responsable_maintenance` both read documents, ask questions, read history and approve **their own** drafts. Privacy administration: `responsable_maintenance` only, plus `MAINTIDOC_PRIVACY_ADMIN_SUBJECTS`. PDF import: local operator, no web route. |
| Upload size | PDF 50 MB, photo 10 MB (was 8), 20 megapixels unchanged. |
| Malware scan | Opt-in, one run per PDF, container without network. If it is enabled but unavailable, the import is refused. |
| TLS | Local proxy in front of the application and Keycloak, 127.0.0.1 only, own CA, not installed in Windows. |
| Refused requests | One audit row each: time, `refused`, HTTP status. No content, address or user. Deleted first when the audit is full. |
| Backup | RPO 24 h, RTO 4 h. Drill on small isolated stores now; the real backup waits for a healthy disk. |
| Qdrant timeouts | One retry on a client-side timeout in `VectorStore.read` and in the restore, then the error as before. |

## 2. Items and evidence

| # | Item | Where | Check |
|---|---|---|---|
| 1 | Upload sizes, type by content, PDF and image limits | `security/http.py`, `security/documents.py`, `scripts/phase1/manual_import.py` | `tests/test_p07_uploads.py`, `test_security_s6_r01.py`, `test_security_web.py` |
| 1 | Malware scan before registration | `scripts/phase1/malware_scan.py`, `docker/malware-scan.compose.yaml` | same file; real scanner with the EICAR test file: `malware-live.xml` |
| 2 | TLS for the application and Keycloak | `docker/tls/`, `scripts/phase7/local_tls.py`, `security/oidc.py` (`MAINTIDOC_AUTH_CA_FILE`) | `tests/test_p07_tls.py`; real Keycloak and proxy: `local_tls.py check` |
| 3 | Qdrant API key | `indexing/vectors.py`, `docker/s2.yaml`, `docker/s4.yaml` | `tests/test_p07_vector_store.py`; restore drill |
| 3 | MinIO as uid 1000 on a new volume | `docker/s1/Dockerfile.minio` | restore drill |
| 3 | Rotation of the three store credentials | section 4 | restore drill |
| 4 | Role matrix, one test per cell, unknown route denied | `security/roles.py`, `security/api.py` | `tests/test_p07_access_controls.py` |
| 5 | Ticket drafts encrypted at rest | `maintenance/creation.py`, `security/tickets.py` | `tests/test_p07_ticket_draft_encryption.py` |
| 6 | One audit row per refused request | `security/http.py`, `security/governance.py` | `tests/test_p07_access_controls.py` |
| 7 | Backup, restore, expiry | `scripts/phase7/store_backup.py`, `recovery/service.py`, `scripts/ops/Backup-LocalState.ps1` | `tests/test_p07_store_backup.py`; `scripts/phase7/restore_drill.py` |
| 8 | 120 navigation and 10 inference requests per minute and user | `security/governance.py`, `security/api.py` | `tests/test_p07_access_controls.py` |
| 9 | Qdrant client timeouts | `indexing/vectors.py`, `recovery/service.py` | `tests/test_p07_vector_store.py` |

Evidence files are local, under `data/phase7/s4/p07/`. Results and counts: CHG-0525 and CHG-0526 (live S1/S2/S3).

## 3. How to use

**Malware scan.** Refresh the signatures regularly (only step with network access), then enable the scan in the shell that starts the import:

```powershell
docker compose -f docker/malware-scan.compose.yaml run --rm signatures
$env:MAINTIDOC_MALWARE_SCAN = '1'
```

**Local TLS.** `local_tls.py prepare`, then `up`, then `check`, then `down`, each with `--output data/phase7/s4/p07/tls-<name>`. The application is at `https://127.0.0.1:18443`; its own HTTP port 18508 stays on loopback. The browser warns about the CA until the owner chooses to trust `private/ca.crt`. Browsers ignore HSTS for an IP address: the header is sent and tested, but it protects only a deployment with a host name.

**Qdrant key on an existing store.** Containers created before this change keep running without a key, and the clients work with both. To turn it on, recreate only Qdrant; the data volume is kept. Do it when no other session or worktree uses the store: a checkout without `QDRANT_API_KEY` in its `.env.s1` can then no longer read it.

```powershell
docker compose -p maintidoc-s1 --env-file .env.s1 -f docker/s1/compose.yaml -f docker/s2.yaml up -d --no-deps qdrant
```

**Backup.** Needs a separate healthy disk. `backup` stops the containers of the project and starts them again.

```powershell
.\.venv\Scripts\python.exe scripts/phase7/store_backup.py backup --project maintidoc-ui-local --destination E:/maintidoc-stores
```

`status` fails when the newest backup is older than 24 h. `restore` writes only to volumes that do not exist yet. Keep apart from the backup: the printed manifest SHA-256, `.env.s1`, and the encryption keys.

## 4. Rotation

Change one credential at a time, with the application stopped. Generate values locally, never in a chat, a command history or a tracked file. Steps 1 to 3 were run on a restored copy in the drill: the new credential works and the old one is refused.

1. **PostgreSQL:** `ALTER USER maintidoc PASSWORD '…'` in the running database (`\password maintidoc` in `psql` keeps it out of the history), then `POSTGRES_PASSWORD` in `.env.s1`. Changing the file alone has no effect on an existing volume.
2. **MinIO:** `MINIO_ROOT_PASSWORD` in `.env.s1`, then recreate `minio`. Only for a volume owned by 1000:1000 (section 5).
3. **Qdrant:** `QDRANT_API_KEY` in `.env.s1`, then recreate `qdrant`.
4. **Encryption key** (`MAINTIDOC_WEB_ENCRYPTION_KEY`: web sessions, checkpoints, photos, drafts): put the new key first and keep the old one after a comma. Data written with the old key stays readable. Remove the old key after the retention time (1 h).
5. **Subject HMAC key** (`MAINTIDOC_SUBJECT_HMAC_KEYS`): same order rule; keep the old key until the audit retention (24 h) has passed.
6. **OIDC client secret:** regenerate it in Keycloak, update the private runtime file, restart the application.
7. **Suspected leak:** rotate at once, delete the web sessions, raise `tokens_valid_after` for the users in the authority file.

## 5. Limits

- **Real backup not done.** C: is nearly full and D: is an unsuitable external disk. Until a healthy disk is connected, the 24 h RPO is **not met** for the real stores. RTO was measured on small stores only.
- **Logical backup and older indexes.** `Recovery` refuses an index built by another version of `src/maintidoc/indexing/`. Any change there, this one included, therefore excludes existing indexes from the logical path until they are rebuilt, and importing the same manual again builds a new index. The volume path has no such condition.
- **Archives are not encrypted.** They hold the documents: use an encrypted disk. A document erased or revoked since stays in older copies until `expire`; 30 days is a proposal, not a decision. Nothing schedules the backup. A failed backup deletes its partial archives; one that was killed leaves them until `expire`.
- **`Backup-LocalState.ps1`** now leaves out `private` folders under `data/` (keys, credentials, sessions). Use `-IncludePrivateRuntime` to copy them.
- **MinIO volumes.** Read-only check on 2026-12-23: 3 of 31 object volumes belong to 1000:1000 (`maintidoc-s1`, `maintidoc-r5`, `maintidoc-p7s2-qual`). The others, `maintidoc-ui-local` among them, belong to root and work only with their existing root container; do not recreate it before a backup and `scripts/phase5/migrate_minio_volume_uid.ps1`. The cause of the S4 `dev01` fault was that a new volume belonged to root; the image now fixes that for new volumes only.
- **TLS.** PostgreSQL, MinIO and Qdrant stay without TLS on loopback, and so does the hop from the proxy to the application. `production-v1`, `docker/production.override.yaml`, public certificates and a real host name are **not tested**. The Keycloak behind the proxy uses the embedded database with a fictitious realm. All clients behind the proxy share one address, so the login quota is shared; forwarded headers are never read, because any local process can reach the HTTP port.
- **Malware scan.** PDFs only; photos are decoded and encoded again instead, and local image import is not scanned. Signatures are as recent as the last refresh, and a clean result is not proof.
- **Rate limits** use fixed minutes, so a burst can cross a boundary. Static files and invalid tokens are not counted; the HTTP capacity and the login quota apply. Several busy tabs can reach 120 per minute.
- **Refused audit.** A request rejected by the HTTP server itself, or a client that disconnects, writes no row. Under a flood, at most 64 refusals wait for their row; the others are refused without one, so that the backlog stays bounded. This departs from "one row each" and needs the owner's acceptance.
- **Drafts.** Drafts written in clear before this change are refused, shown as unreadable in an export, and still purged or erased. In clear: equipment ID, dates, the content hash, and a created ticket, which is the approved record.
- **Qdrant retry** never fired in the live run; only unit tests cover it.
- **PDF web upload** does not exist, so there is no server route to protect.

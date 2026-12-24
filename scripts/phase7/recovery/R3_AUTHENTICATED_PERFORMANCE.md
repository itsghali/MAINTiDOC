# P7-S2 R3 · Authenticated performance

**Scope** — Owner authorized R3 after CHG-0371. Local TEST_ONLY Web, Keycloak and the four authorized R2 source generations. Performance engineering is a local target. Current identity, server-side filtering, cited evidence and human approval for sensitive MCP actions follow the Phase 7 security contract and the official specification §2, pp. 1–2.

## Authorization and integrity

| Boundary | Checks |
| --- | --- |
| HTTP admission | Real OIDC cookies, current grant, token lifetime, current JWKS, introspection, session ownership, applicable CSRF, erasure and quota checks. |
| Bounded documentary read | Full IdP checks at entry and before release. Intermediate service calls check the live session row, authority/JWKS stamps, erasure and cancellation. This scope contains no model calls. |
| Model and job boundaries | Guards remain before and after worker/model calls. The job forces a fresh check before publication, including when the pre-existing experimental timer is configured. Transactional cancellation still wins. |
| Reconstruction | Each selected answer verifies encrypted ownership, expiry, job publication, runtime identity, payload checksum, checkpoint state, current source generations, permissions, evidence and the final receipt. For a private completed session, one documentary pass follows checkpoint validation. Approval flows retain both guards. |
| Storage | Reuse binds a verified SHA-256 to a versioned object and the subject, groups, index, policy revision, extraction generation, endpoint, bucket and object key. Reuse requires a live MinIO stat matching the exact version and live ACL checks. Unversioned and suspended-version objects are downloaded and hashed at every verification. Version checks use supported MinIO object metadata. |
| Browser | Polling uses the owner-bound status route. On completion, the browser fetches one independently reauthorized turn. Reopening verifies the latest five answers. Earlier turns retain their ordered metadata and have an explicit, individually authorized reveal. Navigation, logout and superseded requests discard pending display work. |

Keycloak already pooled HTTP connections in R2. R3 closes the pool with the Web application's lifespan and rejects provider cookies in the shared transport. Network restrictions, timeout and response bounds remain in effect. A warm cookie resolution reads the session twice, decrypts once and verifies one signature. The final read checks for logout/expiry during introspection, and current authority and JWKS bytes must still match the verified identity. Near-expiry renewal keeps the original locking, rotating refresh token, compare-and-swap write and absolute session expiration.

Conversation status reads avoid the governance write lock. Adapter caches die with the request. The binding stamp still checks live factory configuration, while authorization uses current storage state. Ordinary questions use indexed text and profile fields. The source file check reads and hashes the authorized bytes. PDF parsing is reserved for operations that actually render a page.

## Configuration and rollback

- `MAINTIDOC_IDP_RECHECK_SECONDS` defaults to `0`. Leave it unset or at zero for standard local operation.
- `MAINTIDOC_AUTHORIZATION_PHASES=0` disables grouping of remote checks for cookie-authenticated documentary reads.
- `MAINTIDOC_REQUEST_SERVICE_REUSE=0` disables request-scoped adapter reuse.
- `MAINTIDOC_PDF_HASH_CACHE_SECONDS=0` requires a fresh full-object hash even for versioned objects. The default 300-second lifetime limits the receipt, with live version and authorization checks on reuse.
- Restart to apply configuration. Full rollback restores the R2 backend and rebuilt R2 frontend together. Keep the existing session and quota data. The usual runtime compatibility gate may refuse historical answers made on a different code revision. R3 requires no schema migration.

## Reproduction

Use the local TEST_ONLY services and existing login fixture. Run each arm from its own checkout with its frontend built. The benchmark checks the backend was imported from that checkout. The R2 reference is `fda2aef`. Pick a new output directory for every attempt. Run the arms sequentially on the standard loopback port. Set `PLAYWRIGHT_CHROMIUM_EXECUTABLE` to an available local browser when the Playwright default binary is absent.

```powershell
$env:PYTHONPATH = 'src;.;scripts/phase1;scripts/phase7/recovery'
npm --prefix frontend run build
.venv/Scripts/python.exe scripts/phase7/recovery/r3_authenticated_perf.py `
  --arm r3 --runtime <fixture>/private/runtime.json --login-dir <fixture> `
  --browser frontend/e2e/r3-authenticated-perf.mjs `
  --cases data/phase7/s2/recovery/manifests/r2-gold-pages-v1.json `
  --output data/phase7/s2/recovery/<new-run-id>
```

The browser performs normal Keycloak login and submits the frozen question. The isolated benchmark seeds larger conversation sizes by adding ordered references to that arm's genuine completed session. It measures a full API reconstruction separately from the browser's bounded reopen and reads a single completed answer at each size. Repeated references exercise the authorization and checkpoint cost of each turn. They represent a controlled reconstruction fixture. Historic R1-B experiments used five-second IdP rechecks and a different conversation sequence.

## Measurements · 2026-12-21

The post-R2 five-question Web trace with a zero-second IdP recheck had a median of 56 service guards, 106 authorization spans totaling 1.299 s, and 107 introspections per submitted question correlation. The older 34.3 s reopen came from Lot 6. R1-B and the R2 selected-profile run reopened the shared 12-turn workload in 5.57–9.34 s and 5.23 s respectively, with the experimental five-second recheck.

The matched R2/R3 arms used the same nominal-voltage question, four authorized document/index/generation triples, interactive profile, prewarm protocol, Chromium, loopback services and zero-second recheck. The local generation pointers matched all four frozen R2 bindings after the runs. Each arm exercised real OIDC requests and an actual model answer. Counts are per correlated submission, which includes job execution. Durations are inclusive span totals and overlap.

| Operation | R2 count / ms | R3 count / ms |
| --- | ---: | ---: |
| Full authentication resolutions | 107 / 2,996 | 40 / 724 |
| Full authorization spans | 106 / 3,318 | 39 / 752 |
| Intermediate local identity checks | 0 / 0 | 93 / 315 |
| Session database reads | 214 / 435 | 173 / 167 |
| Session decryption | 214 / 30 | 40 / 27 |
| Token signature verification | 321 / 388 | 40 / 67 |
| Keycloak introspection | 107 / 697 | 40 / 151 |
| Keycloak JWKS requests | 107 / 688 | 40 / 150 |
| Local JWKS reads | 321 / 65 | 173 / 31 |
| Authority policy reads | 428 / 87 | 213 / 38 |
| Service guards | 56 / 2,072 | 56 / 259 |
| Service construction | 4 / 1,110 | 4 / 939 |
| PostgreSQL connections | 67 / 1,012 | 67 / 1,373 |
| Generation permission queries | 181 / 647 | 249 / 1,206 |
| Index permission queries | 230 / 1,306 | 230 / 1,839 |
| Registered PDF reads and hashes | 4 / 1,214 | 4 / 781 |
| Object PDF verification spans | 52 / 967 | 52 / 4,206 |
| MinIO object GETs | 12 / 777 | 52 / 3,429 |

The R3 job spent **5.85 s outside traced worker replies and LLM calls**, down from 8.35 s in R2. This interval includes remaining runtime work as well as authorization and I/O. The 2 s engineering target remained unmet. The unversioned local bucket incurred full-byte verification. R2 had reused hash receipts without checking the live object version.

| Turns | R2 / R3 browser reopen | R2 / R3 full history API | R2 / R3 single completed answer API |
| ---: | ---: | ---: | ---: |
| 1 | 2.95 / 2.93 s | 1.75 / 1.27 s | 2.55 / 1.24 s |
| 5 | 5.00 / 3.65 s | 4.06 / 2.05 s | 2.52 / 1.18 s |
| 10 | 7.50 / 3.43 s | 7.28 / 3.13 s | 2.51 / 1.20 s |
| 20 | 12.43 / 3.53 s | 11.14 / 5.26 s | 2.43 / 1.19 s |

Both API arms verified all 20 answers when asked for full history. At 20 turns, the R3 full read used 3 introspections and 80 PostgreSQL connections, down from 303 and 160, with 20 checkpoint checks in each arm (9.8 ms R2, 19.1 ms R3). The R3 browser showed five answers and verified an older answer on demand. The first completed response required 20 introspections in R2 and 3 in R3, with one checkpoint verification in both.

Nominal submission to visible answer took 30.28 s in R2 and 25.19 s in R3. The observed browser interval from the first answer response to the visible DOM was 40 ms and 244 ms, respectively. This measure includes Playwright observation delay. R3 used 18 status-only polls and one conversation read. The R2 control recorded at least 17 conversation reads and no status-only polls. The single completed answer median approached the 1 s target at 1.19 s. These runs do not establish a p95.

The exact shared voltage-range question appeared at 40.47 and 38.00 s in R1-B, and at 30.53 s in the 12-turn R2 run, all with the five-second experimental recheck. At zero seconds, the paired R2 native/Web run showed it in 25.75 s and R3 showed it in 25.12 s. This compares one matching question across stages. R1-B did not run the 1/5/10/20 history fixture. The single-case result does not resolve R2's recorded semantic failures.

## Evidence and status

- [R2 matched browser and traces](../../../data/phase7/s2/recovery/r3-r2-matched-20261221T013540Z/) and [R3 matched browser and traces](../../../data/phase7/s2/recovery/r3-r3-matched-20261221T013800Z/).
- [Correlated operation counts, timing, four document bindings and application file hashes](../../../data/phase7/s2/recovery/r3-r3-matched-20261221T013800Z/comparison.json).
- **451 Windows tests passed**, with one Qdrant client version-probe warning and zero failures. The frontend production build passed. Regression cases cover access expiry, token renewal and rotation, logout and revocation at worker and publication boundaries, group and document access removal, policy changes, account erasure, Keycloak outage, owner isolation, cancellation and concurrent reads. Keycloak authentication, the document services and Web delivery ran locally. Revocation and erasure regressions use isolated test fixtures. [Windows regression](../../../data/phase7/s2/recovery/r3-r3-matched-20261221T013800Z/regression.xml).
- Early control attempts remain in `r3-r2-control-20261221T012900Z`, `r3-r2-control-20261221T013018Z` and `r3-r2-control-20261221T013217Z`. They cover a missing default Chromium executable, missing synthetic turn metadata, and an incorrect backend import from the working checkout. The matched rerun pinned the installed Chromium and asserted the backend checkout. An initial test run exposed missing observability name registration. The names were registered before the passing runs.

**Awaiting Validation.** P7-S2 remains open.

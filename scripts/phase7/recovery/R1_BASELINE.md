# MAINTiDOC — R1 Baseline Report

**Stage:** R1 — Runtime stabilization, complete diagnostic baseline, and trustworthy evaluation\
**Date:** `2026-12-20`\
**Branch / Base HEAD:** `feat/p7-s2-latency-quality` @ `16d6d6e` (plus uncommitted Lot 6 & R1 changes)\
**Status:** `Awaiting Validation` (R1 only; R2–R8 not started)

## 1. Confirmed Root Causes

1. **`CONSISTENCY_FAILED` on completed sessions (`live_workflow.py`, `sessions.py`):**
   - Previously, `runtime_stamp(app)` re-read mutable source files from disk on every `start` and `load_session` (~0.6 s per call). Any file edit while the server ran changed the hash mid-process (`aad618e4...` → `af25f52a...`), causing `SessionStore.record()` to reject valid sessions with a generic `CONSISTENCY_FAILED`.
   - **Fixed in R1:** `freeze_runtime_identity()` freezes an immutable `RuntimeIdentitySnapshot` at startup; `runtime_stamp(app)` returns it in O(1) while preserving strict mismatch refusal (`RUNTIME_REVISION_INCOMPATIBLE` vs `PAYLOAD_DECODE_FAILED` vs `PAYLOAD_CHECKSUM_MISMATCH` vs `CHECKPOINT_INVALID` vs `REVISION_MISMATCH` vs `BUDGET_MISMATCH` vs `STORAGE_KEY_MISMATCH` vs `JOB_BINDING_MISMATCH`). Drift is reported explicitly via `check_runtime_drift()` and authenticated `GET /api/v1/runtime/status`.
   - In live run `r1-baseline-live-20261220T112900Z`: **`0` `CONSISTENCY_FAILED`**.

2. **Prewarm vs first-request contention (`owner-raid`, `153.82 s` → `RESOURCE_LIMIT`):**
   - With `MAINTIDOC_STARTUP_PREWARM=1`, the server became reachable in `5.14 s` while `health=warming`. Turn 1 submitted immediately, spent **`83.36 s` exclusive** inside `request.documentary` waiting on startup activity, and timed out on `runtime.database_lock` after **`60,012.8 ms`** (`RESOURCE_LIMIT`).

3. **Windows commit memory exhaustion under dual CPU workers (`owner-orange-followup`, `68.48 s` → `ENCODING_FAILED` / `INFRA_FAILURE`):**
   - Measured commit curve in `server.stderr.log`:
     - `before_prewarm`: `11.24 GB` free (passed the `7 GiB` guard!)
     - `after_cpu_query`: `2.69 GB` free (`bge-m3` worker used `~7.1 GB` commit)
     - `after_cpu_rerank`: **`106.5 MB` free** (`bge-reranker-v2-m3` nearly exhausted the `47.71 GB` commit limit!)
     - `after_qwen`: **`94.9 MB` free**
   - While query embedding ran fast on the reused worker (`model_loading_seconds=0.0`, **`inference_api_seconds=0.273 s`**), the rerank call failed (`runtime.worker_reply` `36,543.5 ms`, `MAINTIDOC_WORKER_FAILURE read_reply`, `ENCODING_FAILED`). Under 95 MB free commit, `request.service_configuration` also spiked to **`6,463.8 ms`** (`max=6,426.7 ms`).

4. **Misleading evaluation assertions (`frontend/e2e/p7s2-lot6-live.spec.ts`):**
   - Asserted only terminal UI badges (`/^(Terminé|Interrompu|Annulé)$/`), so Lot 6 Run 1 reported `1 passed (12.0m)` despite `owner-raid` abstaining (`233 s`) and `owner-orange` failing with `CONSISTENCY_FAILED` (`98.4 s`).
   - **Fixed in R1:** `scripts/phase7/recovery/eval_protocol.py` + `frontend/e2e/r1-recovery-live.spec.ts` strictly separate **Track A (Smoke)**, **Track B (Functional Correctness)**, and **Track C (Performance)**, and mark `answer` turns without independent review as `PENDING_INDEPENDENT_REVIEW`.

5. **Historical auth/guard amplification (`scratch/p7s2-lot6/traces/traces-3088.jsonl`):**
   - With `MAINTIDOC_IDP_RECHECK_SECONDS=0` (Lot 6 Run 1), `request.service_guard` ran `52x` (`31.8 s`) on Turn 1 and `8x` (`5.3–6.0 s` per turn → `34.3 s` reload).
   - With `MAINTIDOC_IDP_RECHECK_SECONDS=5` (R1 live run), `auth.session_resolve` took `0.83 s` (Turn 1, 2 calls) and `2.88 s` (Turn 2, 4 calls), while `request.service_binding` achieved `16/20` (Turn 1) and `20/24` (Turn 2) cache hits.

## 2. Remaining Hypotheses

- **H1:** Lowering prewarm commit footprint (lazy/single shared CPU worker or unloading query/rerank sequentially under low commit) or raising the `MAINTIDOC_PREWARM_MIN_COMMIT_GB` guard from `7 GiB` to **`>= 14 GiB`** will prevent `95 MB` commit starvation and `ENCODING_FAILED`.
- **H2:** Blocking or surfacing clear UI readiness while `health=warming` (instead of allowing immediate submission into a `60 s` lock timeout) eliminates Turn 1 `RESOURCE_LIMIT`.
- **H3:** Once memory starvation is resolved, real web warm latency will drop close to the direct Python P6-replay (`p50=9.65 s`, `p95=13.68 s`), leaving only residual `auth.session_resolve` (`~0.7 s` per uncached introspection) and PDF/MinIO checks as primary web overhead.
- **H4:** `owner-raid` abstention (`UNEXPECTED_ABSTENTION` in Lot 6 Run 1) and `owner-orange` retrieval/prompt grounding still require live re-verification once runtime stability is restored (R2+/R5+).

## 3. Baseline Measurements Comparison

| Dataset / Run | Type | Cases | Smoke | Correctness | Latency | Key Finding |
| --- | --- | ---: | --- | --- | --- | --- |
| `r1-baseline-live-20261220T112900Z` | Authenticated web (R1) | `2` (interrupted on restart) | `SMOKE_ONLY_PASS` | `FAIL` (`2/2` failed) | T1 `153.82 s`, T2 `68.48 s` | `0` `CONSISTENCY_FAILED`; T1 `runtime.database_lock` `60.0 s`; T2 rerank `ENCODING_FAILED` at `94.9 MB` free commit |
| `r1-historical-reanalysis-20261220` (`scratch/p7s2-lot6/live-run1.json`) | Authenticated web (Lot 6 Run 1 re-evaluated) | `4` | `SMOKE_ONLY_PASS` | `FAIL` (`UNEXPECTED_ABSTENTION`: 1, `DATA_INTEGRITY_FAILURE`: 1, `PENDING_INDEPENDENT_REVIEW`: 2) | T1 `233 s`, T2 `98.4 s`, T3 `140.8 s`, T4 `143.4 s`, reload `34.3 s` | Old Playwright wrongly reported `1 passed (12.0m)` |
| `data/phase7/s2/p6-replay/metrics-candidate-p7s2.json` | Direct Python (historical, no web/IdP) | `50` | N/A | `semantic_reviewed=0/50 PENDING` | `p50=9.651 s`, `p95=13.679 s`, `31/50 < 10 s` | `Recall@5=1.0`, `quotes=55/55`, `unjustified_non_answer=1/42` |

## 4. Tests Executed

- `tests/test_r1_recovery.py` + `tests/test_sessions.py` + `tests/test_p7_s1_contracts.py` + `tests/test_p7_s1_conversations_api.py` + `tests/test_p7_s2_latency_quality.py`: **67 passed** (prior to 1-line `allow_loopback_http=True` test fix in `test_r1_recovery.py`)
- `tests/test_security_consolidation.py` + `tests/test_r1_recovery.py` (after `Jobs._pending_meta` positional-arg compatibility fix): **52 passed, 0 failed** (`16.69 s`)
- Remaining `tests/test_security_*.py` (17 files in prior run): **287 passed** (16 failures were all in `test_security_consolidation.py`, fixed and re-verified `52/52`)
- `npm --prefix frontend run build`: **PASS** (`825 ms`, `0` TypeScript errors)

## 5. Evidence Locations

- Frozen manifest: [r1-baseline-manifest-v1.json](../../../data/phase7/s2/recovery/manifests/r1-baseline-manifest-v1.json)
- Representative cases: [r1-representative-cases-v1.json](../../../data/phase7/s2/recovery/manifests/r1-representative-cases-v1.json)
- Live baseline run (immutable): `data/phase7/s2/recovery/r1-baseline-live-20261220T112900Z/` (`browser-capture.json`, `evaluation.json`, `span-analysis.json`, `failure-classification.md`, `pre-run-environment.json`, `server.stderr.log`)
- Correlated raw traces: `data/phase7/s2/recovery/r1-baseline-20261220T112700Z/traces/traces-14104.jsonl` (`2,411` events, `177` traces)
- Historical re-analysis: `data/phase7/s2/recovery/r1-historical-reanalysis-20261220/` (`lot6-run1-strict-reeval.json`, `lot6-run1-span-analysis.json`)
- Failed startup evidence (UTF-8 BOM, Chromium path): `r1-baseline-live-20261220T112700Z/`, `r1-baseline-live-20261220T112800Z/`

## 6. Remaining Blockers

1. **System commit exhaustion:** dual CPU workers (`bge-m3` + `bge-reranker-v2-m3`) consume `~11.1 GB` commit combined, exceeding the `7 GiB` prewarm guard when free commit is `11–12 GB`.
2. **Prewarm lock contention:** requests admitted while `health=warming` block for `60 s` on `runtime.database_lock`.
3. **Incomplete live baseline (Turns 3–6 + reload):** interrupted by server restart at `11:31:55Z`. Re-run after R2 stabilizes memory/prewarm.
4. **Independent semantic review pending** for historical 50-case P6-replay and `owner-voltage`/`owner-install-failed` answers.

## 7. Recommendation for R2

1. **Fix Windows commit admission & prewarm safety FIRST:** measure true peak commit cost per worker, raise `MAINTIDOC_PREWARM_MIN_COMMIT_GB` default (or serialize/quantize/unload CPU workers when free commit < safe threshold), and never leave Windows below `2–3 GB` free commit.
2. **Coordinate `health=warming` vs request admission:** either wait cleanly for prewarm to release locks before serving Turn 1, or avoid starting prewarm and a live query worker concurrently on the same lock.
3. **Re-run `Run-R1Baseline.ps1` end-to-end** across all 6 representative cases + conversation reload once commit headroom is restored, so R2 has a complete 6/6 + reload baseline before touching retrieval, prompting, or auth caching.
4. **Minor telemetry polish:** document or split `exclusive_ms` per-instance vs merged `inclusive_ms` when parallel sibling spans overlap (observed on `request.service_binding`: `incl=1477.8 ms`, `excl=2174.0 ms`).

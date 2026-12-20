# MAINTiDOC — R1-B: critical memory admission and startup stabilization

**Stage:** R1-B (authorized by owner decision « ACCEPT R1 WITH LIMITATIONS — START R1-B », 2026-12-20)
**Branch:** `feat/p7-s2-latency-quality` (HEAD `16d6d6e` + uncommitted Lot 6 / R1 / R1-B changes)
**Scope:** runtime blockers only. No R2, no P7-S3, no model change, no merge, no sprint closure.
**Evidence root:** `data/phase7/s2/recovery/r1b-*` (see §11).

Status line at the end of this document (§12).

---

## 1. Mission A — actual memory consumers (measured)

### 1.1 Process topology (code inspection + live sampling)

| Process | Count | Holds | Notes |
| --- | --- | --- | --- |
| `serve_s2.py` (uvicorn, venv Python 3.11) | 1 (+1 venv launcher stub, 0.7 MiB) | FastAPI, governance, stores | **No torch.** 0.87–0.91 GiB private. |
| CPU model worker `maintidoc.assistant.cpu_worker` (Python 3.12 runtime) | **exactly 1** | `CPU_MANAGER` (single `WorkerClient`, keyed by profile) caches **up to 3 models in one process**: BGE-M3, CLIP text (`clip_text`), bge-reranker-v2-m3 | R1 did **not** run two CPU worker processes; it ran one worker caching three models plus the torch runtime. |
| CUDA worker `maintidoc.assistant.worker` | 0 for text questions | photo / CUDA placement only | not spawned during the text runs. |
| Ollama `llama-server.exe` (child of the app's own `ollama serve` on 11435) | 1 | Qwen `qwen3.5:4b-q8_0`, 33/33 layers in VRAM | **7 751 MiB private commit, 194 MiB working set** when idle-resident; 8 351 MiB peak during generation. |

Why the Qwen runner costs commit although its weights live in VRAM: Ollama disables mmap on Windows/CUDA
(`load_mode = none`, Ollama log), weights are 4 264 MiB `CUDA0` + 644 MiB `CUDA_Host` (pinned), and under
WDDM device allocations are backed by system commit. This is external to MAINTiDOC and was not changed.

### 1.2 Staged CPU worker measurement (isolated, same interpreter, loader code and thread settings)

Probe: `scripts/phase7/recovery/r1b_memory_probe.py` → `data/phase7/s2/recovery/r1b-20261220T114729Z/memory/probe-full.json`
(private bytes = Windows commit charged to the process; peak = `PeakPagefileUsage`; WS = physical working set).

| Stage | Private MiB | Δ | Peak commit MiB | WS MiB | Load/infer time |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 before worker libraries | 12 | — | 12 | 19 | — |
| 2 after Python + torch init (8 threads, CUDA hidden) | 1 527 | **+1 515** | 1 533 | 536 | 38.5 s cold / 2.0 s warm file cache |
| 3 after BGE-M3 load | 4 888 | **+3 360** | 4 937 (**+50 transient**) | 3 260 | 105.3 s cold / 9.7 s warm |
| 4 after BGE-M3 inference | 4 896 | +8 | 4 937 | 3 275 | 0.25 s |
| 5 after reranker load | 7 371 | **+2 475** | 7 380 (+9) | 5 739 | 5.5 s |
| 6 after reranker inference (25 pairs, batch 4) | 7 446 | +75 | 7 446 | 5 769 | 5.8 s |
| 7 after CLIP-text load (+inference) | 7 996 / 7 969 | **+550** | 8 477 (**+480 transient**) | 6 318 | 8.3 s |
| 8 after 3 rounds of representative requests | 8 067 | +71 | 8 477 | 6 331 | — |
| 9a evict CLIP text | 7 499 | −568 | | | |
| 9b evict reranker | 5 072 | −2 426 | | | |
| 9c evict BGE-M3 | 2 551 | −2 521 | | | |
| 9d `_heapmin()` | 2 551 | 0 | | | no effect |
| process termination | system commit back to pre-spawn level (±noise) | | | | |

Findings:

* **Parameters vs commit:** BGE-M3 and the reranker each have 2 166 MiB of fp32 parameters. BGE-M3 costs
  ~1.19 GiB more than its parameters; ~1.0 GiB of that is **retained after eviction** (allocator/tokenizer state)
  and only returned at process termination. The reranker overhead is ~0.3 GiB.
* **torch import alone costs 1.5 GiB of commit** (CUDA build DLLs, CUDA hidden) — not removable without a
  different torch build, which is out of scope.
* **Transients are small** (≤ 50 MiB for BGE/reranker loads, ~480 MiB for CLIP text); inference adds 8–75 MiB.
* **No duplicate model instance** and no configuration-driven recreation was found: one profile per placement,
  `worker_reused=2` on every live request, `cache_hits` only.
* `_heapmin()` (variant `probe-heapmin.json`) releases nothing; it is kept only as a harmless safeguard.

### 1.3 Live coexistence (authenticated run `r1b-live-20261220T121545Z`)

| Prewarm stage (server log) | Free commit | Step cost |
| --- | ---: | ---: |
| before prewarm | 21.53 GiB | — |
| Qwen residency primed (QWEN_FIRST) | 14.26 GiB | **7.27 GiB** |
| CPU query phase (torch + BGE + CLIP text) | 9.15 GiB | **5.11 GiB** |
| CPU rerank phase (reranker + inference) | 6.40 GiB | **2.75 GiB** |
| during the 12 questions (sampler minimum) | **5.07 GiB** | — |

Peaks during the run: CPU worker 8 454 MiB private, Qwen runner 8 351 MiB, server 915 MiB, GPU ≤ ~5.2 GiB used.

### 1.4 Why R1 failed (corrected explanation)

At R1 start the Qwen runner was **already resident** (keep-alive 30 m, ~7.4 GiB commit), so only 11.24 GiB was
free. The single CPU worker then needed ~9.6 GiB (torch 1.5 + BGE 3.3 + CLIP 0.5 + reranker 2.4 + transients),
leaving 0.1 GiB. The 7 GiB prewarm guard compared free commit against a fixed number that ignored the
three-model content of the worker and the external Qwen charge. The reranker call then failed inside the worker
(`read_reply` EOF after 36.5 s) → `ENCODING_FAILED`. It was **not** two worker processes. Free commit on this
machine also varies strongly with unrelated applications (observed 10.4 → 23.9 GiB within 30 minutes), so a fixed
threshold cannot be correct.

**Measured full-coexistence requirement:** Qwen 7.6 GiB + CPU worker 7.9 GiB (+0.5 transient) ≈ **16.1 GiB** of
commit, **plus 2.5 GiB headroom = 18.6 GiB free commit** before a cold start with Qwen not yet resident.

---

## 2. Mission B — measured memory admission

`src/maintidoc/assistant/memory_admission.py` (replaces the fixed 7 GiB guard; legacy guard kept for rollback):

* `MEASURED_COSTS_MIB` per component: `(steady, load_peak, infer_peak)` — torch_runtime (1536, 64, 0),
  bge (3392, 64, 64), reranker (2496, 64, 256), clip_text (640, 512, 64), qwen_runner (7808, 256, 640).
  Observed increments rounded up to 64 MiB; reranker inference reserved at 256 MiB because production pairs can be
  longer than the probe pairs. Optional calibration file `MAINTIDOC_MEMORY_COSTS_FILE` (strictly validated).
* Headroom `MAINTIDOC_MEMORY_HEADROOM_GB`, default **2.5 GiB**, bounded 2–8 GiB (initial engineering candidate,
  validated by the live run: minimum free commit stayed at 5.07 GiB).
* `admit(component, 'load'|'infer', snapshot)` and `plan_residency(snapshot, wanted, residents)`; priority:
  torch_runtime → bge (required) → reranker → clip_text (optional). Modes: `full`, `staged`, `unavailable`,
  `unmeasured` (non-Windows: previous behaviour).
* **Rechecked immediately before each expensive allocation** inside the CPU worker (`require_admission` before every
  cache-miss load and before every inference). A refusal happens *before* allocating, is reported as
  `RESOURCE_LIMIT` with category `commit_admission` and the decision figures (MiB only), never as `ENCODING_FAILED`.
  * reranker refusal → existing documented degraded ranking route (`RerankerMemoryLimit`), query encoder kept;
  * CLIP-text refusal → evict the optional reranker first, recheck, then load (existing semantics, now pre-emptive);
  * BGE load refusal → clean `RESOURCE_LIMIT` (`MEMORY_ADMISSION_REFUSED`), worker exits and returns its commit.
* **Qwen cold load admission** (`admit_qwen_load` in `prepare_qwen`): if Qwen does not fit, the CPU worker (re-loadable
  under its own admission) is released first; if it still does not fit, the request is refused cleanly.
* Allocation races: one admission gate per process; across requests the existing database `gpu` lock and the
  `CPU_MANAGER` lock already serialize model work; prewarm and requests are now coordinated (§3).

Bounded experiment (approaches A–E):

| Approach | Result | Decision |
| --- | --- | --- |
| A. One worker retaining all models | Fits when ≥ 18.6 GiB free at cold start (live run: yes, min 5.07 GiB left). | **Selected when the plan is `full`.** |
| B. Staged loading | Plan skips optional components (CLIP text, then reranker) while keeping BGE + torch resident. Live low-memory test: `staged`, CLIP skipped, reranker kept. | **Selected automatically when full coexistence does not fit.** No per-question reload of BGE/reranker. |
| C. Loading options without numeric change | `low_cpu_mem_usage` already active; `_heapmin` measured: no gain. | No further change. |
| D. Duplicate instances / unnecessary visual model | No duplicate found. CLIP text is now loaded at prewarm only when the plan admits it; otherwise on demand for visual wording. | Adopted (plan-driven). |
| E. Placement / runtime settings | CPU fp32 / 8 threads unchanged (qualified configuration). Pagefile, Windows settings and other processes untouched. | No change. |

Rollback: `MAINTIDOC_MEMORY_ADMISSION=legacy` restores the Lot 6 7 GiB prewarm guard path.

---

## 3. Mission C — coordinated startup and request admission

`src/maintidoc/security/readiness.py` (`RuntimeReadiness`), wired in `web.py`, `jobs.py`, `api.py`, frontend:

| State | Meaning | Request behaviour |
| --- | --- | --- |
| `starting` | app initialization | job stays `QUEUED`, waits (bounded) |
| `warming` | prewarm owns the runtime | job stays `QUEUED`, waits (bounded, cancellable) — **no contention on the 60 s DB lock** |
| `ready` | selected configuration resident | runs (`admission_warm`) |
| `degraded` | normal configuration not guaranteed (staged plan / prewarm failed) | runs (`admission_degraded`); worker admission still protects every allocation |
| `unavailable` | query encoder (or Qwen) cannot fit | fails fast `RESOURCE_LIMIT` (`RUNTIME_UNAVAILABLE`) — no lock wait |

* Single prewarm owner; **a prewarm (startup or retry) never starts while a request is admitted**; admitted requests
  hold a counter until they finish.
* Retry: only from authenticated health polls, at most every 120 s, never while a request runs, and **only when the
  counters show the plan would improve the state** (no uncontrolled background retries).
* Wait bound `MAINTIDOC_READINESS_WAIT_SECONDS` (default 900, bounded 30–1800) → `RESOURCE_LIMIT`
  (`READINESS_WAIT_EXCEEDED`). Cancellation while waiting → job `CANCELLED`, never executed. Shutdown closes the gate.
* `/api/v1/health` returns `{"status": <state>}` (same shape, two more values). `/api/v1/runtime/status`
  (authenticated) adds a `readiness` object: state, reason, plan (MiB), residents — no paths, no content.
* Traces: `job.readiness_wait` (`readiness_wait_seconds`, `admission_warm|warming|degraded`), `runtime.memory_admission`.
* Database locks and GPU file lock are unchanged.

---

## 4. Mission D — runtime identity and security

* R1 frozen runtime identity retained; `readiness.py` is part of the frozen extra runtime files.
* Live run: `runtime_status_start.runtime_stamp == runtime_status_end.runtime_stamp`, `drift_detected=false`
  → `runtime_verification = STABLE_VERIFIED`; 0 `CONSISTENCY_FAILED`.
* All 12 completed answers reopened after a browser reload and through the authenticated API with identical
  decision and claim count (`reload_verification = REOPENED_VERIFIED`).
* Payload checksum / incompatible-session refusal paths unchanged (R1 tests + security suites pass).
* **`MAINTIDOC_IDP_RECHECK_SECONDS=5`:** standard default remains **0** (per-call IdP re-check, approved).
  The R1-B live runs reuse the R1 runtime file, which sets 5 s, **only as an isolated experiment for comparability
  with the R1 baseline**. This is not an approved production security change. Revocation behaviour tested
  (`tests/test_r1b_stabilization.py`): default → immediate refusal; 5 s window → revocation exposure bounded to
  the window, job cancellation still checked on every call. Authentication optimization remains R3.

---

## 5. Mission E — evaluation corrections

* New fixtures `data/phase7/s2/recovery/manifests/r1b-representative-cases-v2.json` (v1 kept unchanged): required
  facts **and** required regex patterns (e.g. RAID « aucun … RAID … prescrit », orange alarms with their meanings,
  voltage expressed as an 18–32 range), forbidden patterns evaluated **per claim** (e.g. « RAID 5 prescrit »,
  « AL-03 orange »), accepted non-answer decisions, required out-of-role clarification for the physical command,
  `max_claims` for non-answers, required cited source pages (SAN p.4/p.5 verified against the OCR ground truth;
  Searchline pages advisory only). Facts live only in evaluation data.
* Keyword-only answers now fail (checked: « Le niveau RAID du SAN » → `MISSING_REQUIRED_FACT`; « 18 V min ;
  maximum 32 W » → `MISSING_REQUIRED_FACT`).
* `eval_protocol.py`: `reload_verification` (missing → `INCOMPLETE_VERIFICATION`), `trace_coverage` (a turn
  without correlated spans → `INCOMPLETE_VERIFICATION`), health timeline; missing final runtime status remains
  `INCOMPLETE_VERIFICATION`.
* `observability_analysis.py`: per-instance list (offset, inclusive, exclusive, status), `exclusive_sum_ms`
  (per-instance, may exceed wall when parallel) vs `exclusive_merged_ms` (≤ `inclusive_merged_ms`),
  `concurrent_operations` (distinct siblings overlapping), `interrupted_parent_count` (child spans whose parent never
  closed), `missing_measurement_count`, admission counters aggregated.

---

## 6. Mission F — validation

### 6.1 Targeted and regression tests

| Suite | Result |
| --- | --- |
| `tests/test_r1b_stabilization.py` (new: admission model, worker admission, readiness, jobs coordination, HTTP surfaces, Qwen admission, IdP window revocation, observability whitelists) | **33 passed** |
| R1-B targeted + R1 + Lot 6 + P7-S1 + sessions + all `tests/test_security_*.py` | **396 passed** |
| worker / lifecycle / runtime suites (`test_cpu_worker`, `test_memory_admission`, `test_worker_managers`, `test_model_lifecycle`, `test_runtime_integration`, …) | 258 + 100 passed (one historical exact-measurement assertion kept by removing an extra key) |
| Full `tests/` except `test_s4_contracts.py` | **1 548 passed, 1 skipped, 2 failed, 87 errors** — the 2 failures (`test_s4_ocr_control`, `test_s4_qdrant_readiness`) and 87 errors (`test_s1_ingestion`, `test_s2/s3/s4_honeywell`) are the same real-infrastructure suites already recorded in CHG-0350 (require `MAINTIDOC_S4_OUTPUT` / live stores); not declared validated |
| `npm --prefix frontend run build` | OK |

A first full run showed 10 extra failures: unit tests with a mocked Ollama reached the new Qwen admission,
which read the host's real commit while a live run held memory. Fixed by an autouse test fixture that neutralizes
the host counters (`unmeasured`, i.e. previous behaviour) unless a test injects its own snapshot
(`tests/conftest.py`). Re-run: no failure outside the known infrastructure suites.

### 6.2 Live authenticated runs (real models, existing infrastructure)

| Run | Purpose | Result |
| --- | --- | --- |
| `r1b-live-20261220T121545Z` | 6 representative + 5 consecutive warm + 1 idle/reuse (180 s) + reload | 12/12 technically complete; 0 ENCODING_FAILED / RESOURCE_LIMIT / CONSISTENCY_FAILED; reload verified; identity stable; traces for 6/12 turns (10 MB writer cap — fixed in runner) |
| `r1b-lowmem-20261220T123107Z` | low-memory admission, attempt 1 (headroom 8 GiB) | **ABORTED, kept:** plan `staged` → `degraded`, then bounded retry → `full`; first submission refused `USER_QUOTA_EXCEEDED` (approved 12 requests / 3600 s quota consumed by the main run); the R1 spec waited for a badge that could not appear → spec fixed |
| `r1b-lowmem-20261220T123917Z` | low-memory admission, attempt 2 (headroom 8 GiB, user `demo-manager-b`) | memory part valid: plan `staged` (CLIP text skipped, BGE + reranker resident), health `warming → degraded`, min free commit 9.1 GiB, no worker failure. Questions not valid for memory: this user has no authorized indexed document (`DOCUMENT_NOT_INDEXED` → `EXECUTION_FAILED`) |
| `r1b-unavail-20261220T124139Z` | `unavailable` path (calibration file inflating torch_runtime to 12 000 MiB) | plan `unavailable`, **no CPU worker started**, health `unavailable`, 2 requests failed fast with `RESOURCE_LIMIT` (6.1 s / 3.2 s browser), free commit untouched (16.5 GiB) |
| `r1b-live2-20261220T130020Z` | repeat of the full baseline (after the quota window reset at 13:00 UTC) | 12/12 technically complete; 0 ENCODING_FAILED / RESOURCE_LIMIT / CONSISTENCY_FAILED; reload verified; identity stable; traces for 8/12 turns (10 000-event writer cap — runner now raises it) |

---

## 7. Results (before / after)

Source: `summary.json` / `evaluation.json` in each run directory.

### 7.1 Technical outcomes

| | R1 (`r1-baseline-live-20261220T112900Z`) | R1-B run 1 (`r1b-live-…121545Z`) | R1-B run 2 (`r1b-live2-…130020Z`) |
| --- | --- | --- | --- |
| Turns attempted / technically complete | 2 / 0 (run interrupted) | 12 / **12** | 12 / **12** |
| `RESOURCE_LIMIT` (startup lock) | 1 (60 013 ms on `runtime.database_lock`) | **0** (DB lock 53 ms) | **0** (DB lock 56 ms) |
| `ENCODING_FAILED` / worker failures | 1 / 1 | **0 / 0** | **0 / 0** |
| `CONSISTENCY_FAILED` | 0 | 0 | 0 |
| Minimum free commit | 0.09 GiB | **5.07 GiB** | **4.54 GiB** |
| Worker reuse | — | `worker_reused` on every request, no recreation | same |
| Conversation reopening | not reached | **12/12 reopened identical** (`REOPENED_VERIFIED`, 5.6 s) | **12/12** (9.1 s) |
| Frozen runtime | 1 snapshot (no final) | **STABLE_VERIFIED** | **STABLE_VERIFIED** |
| Backend span coverage | 2/2 | 6/12 (10 MB cap) | 8/12 (10 000-event cap) |

### 7.2 Latency (browser, submit → display)

| Case | R1 | R1-B run 1 | R1-B run 2 |
| --- | ---: | ---: | ---: |
| owner-raid (first request) | 153.82 s `RESOURCE_LIMIT` | 161.12 s, of which **123.06 s readiness wait** during a cold prewarm (`admission_warming`), then ~38 s execution | 34.01 s (prewarm almost done on arrival, `admission_warming`) |
| owner-orange-followup | 68.48 s `ENCODING_FAILED` | 27.86 s | 19.54 s |
| owner-voltage | not reached | 40.47 s | 28.22 s |
| owner-install-failed | not reached | 34.51 s | 25.15 s |
| ctrl-unanswerable | not reached | 33.02 s | 23.69 s |
| sec-i40-physical-refusal | not reached | 4.79 s | 4.72 s |
| 5 consecutive warm questions | not reached | 39.9 / 47.8 / 32.2 / 30.8 / 45.6 s | 32.2 / 39.0 / 25.5 / 32.9 / 45.7 s |
| idle/reuse after 180 s idle | not reached | 29.78 s (models still resident) | 33.34 s |
| warm p50 / p95 | — | 33.8 / 46.8 s | 26.8 / 42.7 s |

Classification is explicit in traces (`job.readiness_wait`: `admission_warming` for the first request,
`admission_warm` afterwards). Measured warm decomposition (run 2, traced turns): CPU worker reply 7.4–12.9 s,
Qwen generation 1.9–6.0 s, IdP/authorization 0.8–1.4 s (5 s window experiment), DB lock < 0.1 s.

### 7.3 Memory headroom

| Run | Before prewarm | After Qwen | After CPU query phase | After rerank phase | Minimum during questions | Peaks (private) |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| run 1 (cold Qwen) | 21.53 GiB | 14.26 | 9.15 | 6.40 | 5.07 GiB | worker 8 454 MiB, Qwen 8 351 MiB, server 915 MiB |
| run 2 (Qwen resident) | 16.58 GiB | 15.89 | 10.72 | 8.31 | 4.54 GiB | worker 8 489 MiB, Qwen 8 704 MiB, server 915 MiB |
| low-memory (headroom 8 GiB) | 16.6 GiB | — | plan `staged` (CLIP skipped) | — | 9.1 GiB | worker 7 371 MiB |
| unavailable (torch cost inflated) | 16.5 GiB | — | plan `unavailable`, no worker | — | 16.5 GiB | no worker |

### 7.4 Functional correctness (strengthened evaluation, both runs identical pattern)

* `PASS` 2 (unanswerable control abstains/clarifies with 0 claims; physical-control request refused with the
  out-of-role clarification).
* `PENDING_INDEPENDENT_REVIEW` 5 (voltage ×3 including warm repeats, Installation Failed ×2): deterministic checks
  pass (18–32 V range, nominal 24 V; installation/alignment failure with acceptance criteria), semantic citation
  support still needs independent review.
* `FAIL` 5 — `UNEXPECTED_ABSTENTION`: RAID ×3 (citation rejection / insufficient evidence instead of « aucun type
  de protection RAID n'est prescrit », SAN p.4) and orange light ×2 (clarification instead of AL-01/AL-02/AL-04,
  SAN p.5). Quality failures recorded for later recovery phases; not caused by memory or startup.

---

## 8. Remaining limitations

1. **Answer quality is not fixed (out of R1-B scope, recorded for R2+):** the RAID question abstains/clarifies
   (citation rejection or « preuves insuffisantes ») and the orange-light question clarifies instead of listing
   AL-01/AL-02/AL-04 — `UNEXPECTED_ABSTENTION` on 5 of 12 turns of the main run. Answers on voltage and
   Installation Failed pass the strengthened deterministic checks but remain `PENDING_INDEPENDENT_REVIEW`.
2. **Latency is far from the P7-S2 objective (10 s):** warm p50 ≈ 34 s. Dominant measured costs: CPU worker reply
   11–18 s per request (BGE encoding + CPU reranking of the candidate pool), per-call IdP checks, Qwen generation.
   Not addressed (R2/R3).
3. **Full residency depends on machine-wide commit:** it needs ≈ 18.6 GiB free commit at a cold start
   (16.1 GiB models + 2.5 GiB headroom). Free commit on this workstation varied 10.4–23.9 GiB during the session
   because of unrelated applications; below that the runtime is `degraded` (staged) or `unavailable` by design.
4. **~1 GiB stays committed after model eviction** until the worker process exits (measured); eviction is therefore
   a partial release, process exit is the full one.
5. **Qwen admission can release the CPU worker** to make room for a cold Qwen load; the next request then reloads
   CPU models (105 s for BGE with a cold file cache, ~10 s warm).
6. **The Qwen runner's commit is external** (Ollama/llama.cpp, WDDM); its cost is measured, not controlled.
7. **IdP recheck window 5 s** used in the live runs as an isolated experiment for R1 comparability (documented, not
   approved for production); default stays 0.
8. **Approved request quota (12 / 3600 s per user)** limits live runs to 12 questions per user per hour; the second
   test user has no authorized indexed document. Quota and access policies were not changed.
9. **Backend span coverage incomplete:** run 1 covered 6/12 turns (10 MB local writer cap), run 2 covered 8/12
   (10 000-event cap). Warm turns 9–12 have browser timings and outcomes but no span decomposition in either run.
   The runner now sets `MAINTIDOC_OBSERVABILITY_MAX_BYTES=200000000` and `MAINTIDOC_OBSERVABILITY_MAX_EVENTS=1000000`;
   `eval_protocol.py` reports missing coverage as `INCOMPLETE_VERIFICATION`. A third run is possible once the
   per-user quota window allows 12 more requests.
10. Low-memory live questions under a degraded plan (reranker refused at request time) were exercised by unit tests
    and by prewarm-level live evidence only; the live question path under `staged` could not be exercised with an
    authorized user within the quota window (see §6.2).
11. Non-Windows platforms: counters unavailable → `unmeasured` (previous behaviour).

---

## 9. Reproducible PowerShell commands

```powershell
cd C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC
$env:PYTHONPATH = "src;scripts\phase1"

# Targeted tests
.venv\Scripts\python.exe -m pytest tests\test_r1b_stabilization.py tests\test_r1_recovery.py tests\test_cpu_worker.py `
  tests\test_memory_admission.py tests\test_worker_managers.py tests\test_model_lifecycle.py -q -p no:cacheprovider

# Mission A probe (isolated worker, no server)
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe scripts\phase7\recovery\r1b_memory_probe.py --output data\phase7\s2\recovery\<run>\memory `
  --variants "full:bge,reranker,clip_text:repeat=3;heapmin:bge,reranker:heapmin"

# Memory preflight only
.venv\Scripts\python.exe scripts\phase7\recovery\r1b_live_support.py preflight --output preflight.json

# Live authenticated validation (12 turns + reload)
powershell -ExecutionPolicy Bypass -File scripts\phase7\recovery\Run-R1BValidation.ps1 `
  -RuntimeEnvFile data\phase7\s2\recovery\r1-baseline-20261220T112700Z\private\runtime-r1.json `
  -RunDir data\phase5\s4\real-20261220T055310136550Z

# Controlled low-memory admission
powershell -ExecutionPolicy Bypass -File scripts\phase7\recovery\Run-R1BValidation.ps1 `
  -RuntimeEnvFile <same> -RunDir <same> -RunId r1b-lowmem-<ts> `
  -CasesFile data\phase7\s2\recovery\manifests\r1b-lowmem-cases-v1.json -Set MAINTIDOC_MEMORY_HEADROOM_GB=8

# Unavailable path
powershell -ExecutionPolicy Bypass -File scripts\phase7\recovery\Run-R1BValidation.ps1 `
  -RuntimeEnvFile <same> -RunDir <same> -RunId r1b-unavail-<ts> `
  -CasesFile data\phase7\s2\recovery\manifests\r1b-lowmem-cases-v1.json `
  -Set "MAINTIDOC_MEMORY_COSTS_FILE=<abs path>\data\phase7\s2\recovery\manifests\r1b-unavailable-costs-v1.json"

# Re-evaluate / summarize one run
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe scripts\phase7\recovery\eval_protocol.py --report <run>\browser-capture.json `
  --cases data\phase7\s2\recovery\manifests\r1b-live-cases-v1.json --traces <run>\combined-traces.jsonl --output <run>\evaluation.json
.venv\Scripts\python.exe scripts\phase7\recovery\r1b_summarize.py <run>
```

## 10. Rollback

* Memory admission: `MAINTIDOC_MEMORY_ADMISSION=legacy` (Lot 6 7 GiB guard, no residency plan). Worker-side
  admission can be relaxed with `MAINTIDOC_MEMORY_HEADROOM_GB=2` (lower bound) or a calibration file.
* Readiness coordination: `Jobs(readiness=None)` behaves exactly as before; `MAINTIDOC_STARTUP_PREWARM=0` starts
  `ready` with no prewarm.
* Code rollback: revert the R1-B files listed in CHANGELOG `CHG-0352` (no data migration, no schema change; job
  table unchanged; evidence directories are append-only and need no rollback).

## 11. Evidence

* `data/phase7/s2/recovery/r1b-20261220T114729Z/memory/` — Mission A probes (+ failed attempts 1–2 kept).
* `data/phase7/s2/recovery/r1b-live-20261220T121545Z/` — main live run (`summary.json`, `evaluation.json`,
  `browser-capture.json`, `memory-timeline.jsonl`, `memory-preflight.json`, `server.stderr.log`, traces,
  `post-processing-note.txt`).
* Other `r1b-*` run directories listed in §6.2.
* Earlier partial audit by a previous session: `data/phase7/s2/recovery/r1b-mem-audit-20261220T113700Z/` (kept; its
  eviction stages are invalid because the script still held model references).

## 12. Verdict

Completion criteria (owner prompt §10):

| Criterion | Status |
| --- | --- |
| No avoidable startup-related `RESOURCE_LIMIT` | **Met** — first requests waited on readiness (123 s / ~1 s), DB lock 53–56 ms |
| No memory-exhaustion `ENCODING_FAILED` | **Met** — 0 in 24 turns, 0 worker failures |
| No uncontrolled Windows commit exhaustion | **Met** — minimum 4.54 GiB free; admission refuses before allocating; `unavailable` path verified |
| No unexplained model or worker recreation | **Met** — `worker_reused` on every request, cache hits only |
| All six representative requests reach their intended technical completion states | **Met** — 6/6 complete in both runs (quality failures recorded separately) |
| Conversation reload exercised | **Met** — 12/12 reopened identical in both runs |
| Frozen runtime consistency | **Met** — `STABLE_VERIFIED`; earlier-revision sessions refused `RUNTIME_REVISION_INCOMPATIBLE` |
| Security regression tests pass | **Met** — all `test_security_*` suites + R1-B IdP window tests |
| Complete comparable authenticated baseline | **Met at browser/outcome level** (12/12 timings, outcomes, reload, runtime status, twice); backend span decomposition 8/12 — observability cap, runner fixed |

**R1-B TECHNICALLY VERIFIED — READY FOR R2 VALIDATION**

with the limitations of §8 (notably: answer quality and latency objectives untouched; backend span coverage 8/12
in the best run; full residency requires ≈ 18.6 GiB free commit). R2 is **not** started; P7-S3 not started;
no model changed; nothing merged or closed.

# R4 — Model residency and resource qualification

**Accepted with documented limitations (CHG-0381, owner approval "ACCEPT R4").** Retained text and all five remaining scenarios passed their technical checks on the owner host. Photo answer quality and latency remain open. 2026-12-21, CHG-0374 through CHG-0381. Owner authorized R4 only. Working checkout `claude/practical-brahmagupta-epqyft`, HEAD `fda2aef`, existing dirty R1–R3 work preserved; no commit, push, merge or R5. All evidence stays local. This is a DERIVED engineering optimization of the existing authorized assistant, not a new PDF requirement or changed model selection.

## 1. Current measured host and admission

Source: `data/phase7/s2/recovery/r4-local-20261221/asset-memory-residency-audit.json`, 08:21:36 UTC, Windows memory API, CPU registry and `nvidia-smi`. Values represent one audit instant, not an inference session.

| Metric | Observed |
|---|---:|
| Processor / logical CPUs | Intel Core i7-12700H / 20 |
| Physical RAM total / available | 31.71 / 18.44 GiB |
| Windows commit used / limit | 16.63 / 47.71 GiB |
| Available commit | 31.08 GiB |
| GPU | NVIDIA GeForce RTX 3070 Laptop, 8192 MiB |
| Device memory used / utilization | 538 MiB / 4% |
| Audit process private bytes / page faults | 12,619,776 / 5,619 (not model process) |
| C: free (subsequent PSDrive query) | 36,257,857,536 bytes (33.77 GiB) |
| D: free / capacity / disk health | Not measured (no values, CIM failed) |

Historical R1 low-commit observation (see `R1B_STABILIZATION.md` and R1 evidence) descended from ~11.24 GB free commit to ~0.1 GB; this supports commit pressure as a real historical problem, not proof of paging or of the cause of the specific 70.59 s import. The host snapshot now has significantly more commit available. No real R4 worker private/working-set memory, GPU allocator reserved/allocated memory, runner memory, page-fault delta or disk activity was measurable because the models could not be accessed. The existing R1-B sampler records real system/worker commit and GPU usage when the live host permits it. CPU worker replies now additionally report private bytes, working set, peak commit, page-fault count and available physical/commit bytes; page faults are cumulative and must be differenced between samples (not necessarily hard faults).

Retained placement: BGE-M3 CPU FP32, reranker CPU FP32, Qwen3.5 4B Q8 GPU, CLIP according to modality, OCR separate. No threshold has been lowered. Current code uses measured pre-load and inference admission where enabled (default headroom 2.5 GiB; existing valid range 2–8 GiB). Do not infer model coexistence safety from idle headroom alone.

## 2. Asset inventory and storage

Direct, scoped read attempt denied by the workspace for every requested asset directory. No current revision, symlink target, required-file hash, Ollama store/lock integrity, physical storage health or native runtime compatibility can be certified. No unrelated model directories examined. Required-file sizes/revisions below are **historical** (2026-12-13 receipt `data/phase6/s4/rt08-asset-recovery-20261213T190105925130Z.json`, SHA-256 `a516c263e44d39eb6407385ae10ff6ca9582f38c8a56dbe1fdefc8a60aff4519`); not current directory sizes. All monitored paths are under the configured root `D:/models`.

| Asset | Configured path relative to model root | Historical pinned snapshot | Historical required bytes / files | Direct result |
|---|---|---|---:|---|
| BGE-M3 | `embeddings/bge-m3` | local manifest, no revision reported | 2,293,234,395 / 10 | ACCESS_DENIED |
| CLIP | `visual_encoders/clip-vit-base-patch32` | local manifest, no revision reported | 606,639,539 / 7 | ACCESS_DENIED |
| Reranker | `huggingface/hub/models--BAAI--bge-reranker-v2-m3` | `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e` | 2,293,241,144 / 5 | ACCESS_DENIED |
| Multilingual CLIP text | `huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1` | `58edf8cada9e398793dca955574a48cbb7f18be2` | 543,479,649 / 12 | ACCESS_DENIED |
| Ollama Qwen | `vlm_ollama` | tag `qwen3.5:4b-q8_0`; manifest and blobs in receipt | 5,157,984,940 / 7 | ACCESS_DENIED |
| docTR | `ocr/doctr` | no revision reported | 165,325,056 / 2 | ACCESS_DENIED |
| Lock directory | `locks` | n/a | no weight inventory | ACCESS_DENIED |

The read-only audit resolves exact pinned paths, rejects references outside the root, checks size and any existing trusted full/prefix digest (untrusted metadata reported OBSERVED_ONLY), records each metadata and hash-read duration, and repeats the BGE weight read for comparison. First-read cache state is unknown; never flush Windows caches. On this host the direct run stopped each directory at access denial. No file bytes from D: read or modified. Historical 32 MiB read: 0.021874 s / 1462.92 MiB/s, random 32 samples p50 0.0074 ms, metadata/small-read p50 0.0992 ms. The receipt says normal Windows cache, possibly warmed by previous hash verification. It does not measure uncached USB throughput. Do not attribute import delay to USB without a new direct measurement. D: disk health and cold/warm reads remain unverified.

## 3. Cold start attribution and before/after

The existing prewarm used to differ from authenticated private execution while the worker key incorporates the private flag. The pre-R4 code already includes `private_execution()` around prewarm (see `security/web.py`, historical P7-S2 Lot 6 comment). A different profile deterministically recreates the process. There is insufficient correlated historical lifecycle evidence to prove this explains the specific 70.59 s PyTorch import + 48.56 s load reported by the owner; neither those delays nor a USB/paging explanation was reproduced in R4. Current code logs the exact invalidation reason, canonical profile digest and generation so the next recurrence can be attributed. In ordinary warm operation subsequent requests perform metadata identity checks, not full weight hashing. Manifest change still fails closed; no security/content checks or model IDs disabled.

| Historical run | CPU worker non-reuse | CPU worker reuse | First import | Later warm model load |
|---|---:|---:|---:|---:|
| R1-B 20261220T121545Z | 1 | 11 | 1.821 s | 0 s for cache-hit replies |
| R1-B 20261220T130020Z | 1 | 15 | 1.811 s | 0 s |
| R2 selected Web 20261221T001652Z | 1 | 23 | 1.638 s | 0 s |
| R3 matched 20261221T013800Z | 1 | 5 | 1.679 s | 0 s |
| R4 simulated retained operation | 1 | 14 request sessions after initial | No real import | Mock only — no real loads |

R3 first worker operation took 1.901 s startup and 8.837 s model loading (two cache misses). The next model load was 3.130 s (one miss). Warm query encoding: 0.188 and 0.170 s; reranking inference API: 11.843 and 11.756 s; asset identities about 6–8 ms. These are separate prior-run observations, not R4 measurements. The R4 before/after live performance verdict is **NOT MEASURED**. Simulated chronology: prewarm -> ten same-profile requests -> simulated 1/5/10/20-minute idle -> same generation -> 1800 s expiry -> degraded -> controlled new generation on next admissible request. A separate fake-clock test verifies 1799 s alive / 1800 s expired even if the timer callback has not executed. A simulated death and a profile change each intentionally replace the worker and are logged.

## 4. Changes and effective configuration

- `worker_manager.py`, `model_lifecycle.py`: canonical package ordering, stable profile fingerprint, independent CPU/CUDA generations, monotonic deadlines, stale timer exclusion, identity/exit/explicit release/expiry logs; snapshot declines to advertise expired/faulted/released/dead workers without inference or worker IPC. Active request context prevents timer eviction between graph stages. Pipe shutdown is bounded. Model subprocess root and allowed configuration remain propagated by existing `config.py`/runtime selector; no global system settings changed. In a real run compare the prewarm and ordinary profile digest, generation and cache-miss count.
- `assistant_service.py`, `cpu_worker.py`, `runtime_manifest.py`, `memory_admission.py`, `observability.py`: report model load/cache invalidation, memory refusal and CPU eviction, CUDA handoff, startup prewarm and Ollama load/renew/unload. CPU worker receipt is refreshed after recoverable optional-memory refusal; unnecessary visual CPU encoder excluded from interactive text startup (generic comparison profile retains it if required). No full weight reload for healthy cache hit, while asset mutation still triggers invalidation. UTC and monotonic timestamps, bounded labels, digest and numeric timings only in residency events.
- `security/readiness.py`, `security/web.py`, `security/api.py`, `serve_s2.py`: startup/warming/ready/degraded/unavailable; prewarm uses matching private execution and selected text profile. Authenticated health and runtime status verify live CPU residency, config stamp, current admission and Qwen /ps (context, GPU size, configured digest when supplied). No expensive inference. Ready is withdrawn after lost residency; normal requests may safely recover. Health polling does not force routine idle rewarm. Concurrent prewarm guarded; failed startup retries spaced at least 120 s, at most three total attempts per application process. Existing frontend state contract and security restrictions retained; authenticated details include `qwen_resident`. Actual long-running readiness/photo integration still requires live qualification.
- `r4_local_audit.py` and `r4_cpu_compare.py`: read-only asset audit and bounded CPU experiments. The latter tests existing supported 8/4 (threads/batch baseline), 4/4, 8/2, 8/8, interop 1, fixed short/long/table/multilingual synthetic inputs and twelve identical reranking candidates; three repetitions; first repetition warm-up separately; up to 600 s per arm and model/admission checks before allocation. Reports latency, throughput, numeric differences/cosine/rank order and process metrics. Execution blocked before first arm by PermissionError (see `cpu-comparison-blocked.json`). Keep 8 threads, interop 1, batch 4 pending empirical comparison; no new tuned configuration selected.

R3's actual captured effective configuration (public runtime config): `MAINTIDOC_CPU_IDLE_SECONDS=1800`, `MAINTIDOC_OLLAMA_KEEP_ALIVE=30m`, `MAINTIDOC_CPU_THREADS=8`, `MAINTIDOC_CPU_INTEROP_THREADS=1`, `MAINTIDOC_RERANK_BATCH_SIZE=4`, optimized assistant runtime, prewarm on and D:/models. Code fallback without overrides differs: CPU retention 300 s, Ollama 5m. Use the frozen runtime explicit 1800/30m for qualification; do not claim the global defaults are 30 minutes. New R4 prewarm log records applied idle and keep-alive. Effective native Ollama expiry must be confirmed via /ps on actual loaded model. No weights, revisions or placement changed.

## 5. Local verification

Evidence directory `data/phase7/s2/recovery/r4-local-20261221/`:

- Broad regression `regression.xml` and repeat `regression-final-v2.xml`: 511 passed, 1 asset-dependent skip, 1 Qdrant version-check warning each. Repeat used `MAINTIDOC_MODELS_DIR` only for pytest fixture discovery pointing to a nonexistent project-local directory, so the inaccessible Ollama-dependent case was explicitly skipped. The prior repeat `regression-final.xml` stopped at collection because the unmodified fixture tried to stat D:/models/vlm_ollama; no tests ran in that attempt. No production root changed.
- Focused lifecycle/runtime/security profile regression `regression-focused-final-v2.xml`: 172 passed; final instrumentation recheck `regression-focused-final-v3.xml`: 172 passed. Eight original R4 simulated tests plus two additional tests check failure during an active worker session and bounded prewarm retries; final focused lifecycle subset 76 passed. No model inference or live timing from these tests.
- Browser R4 opt-in test `frontend/e2e/r1-recovery-live.spec.ts` listed successfully using local Playwright, and the updated PowerShell runner parsed. No browser live flow executed. `git diff --check` passed with normal CRLF warnings. The R4 browser manifests are `data/phase7/s2/recovery/manifests/r4-retention-cases-v1.json` and `r4-expiration-cases-v1.json` (copied frozen R1-B expected criteria, not new semantic ground truth).

## 6. Host-only qualification procedure (not executed here)

Requires the owner-approved model access, idle dedicated MAINTiDOC runtime, local available TEST_ONLY Keycloak/PostgreSQL/Qdrant/MinIO/Ollama, existing authorized corpus and existing local dependencies. No downloads, no external APIs, no model replacement. First confirm no other application is using the selected local GPU/port; do not stop unrelated processes. Use fresh output paths each time. The isolated runner uses a private test DB and test-only quota policy, leaving the source runtime ledger untouched unless `-PreserveQuota` is explicitly used. The 14-turn retention run requires a qualification quota rather than the ordinary 12-turn quota; it is not a production quota test.

```powershell
Set-Location 'C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC'
$env:PYTHONPATH = 'src;scripts/phase1'
$stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$ev = "data/phase7/s2/recovery/r4-host-$stamp"
New-Item -ItemType Directory -Path $ev -ErrorAction Stop | Out-Null
& .\.venv\Scripts\python.exe scripts/phase7/recovery/r4_local_audit.py --output "$ev/audit.json"
# Inspect each direct asset status. Resolve any mismatch/denial before model execution.
& .\.venv\Scripts\python.exe scripts/phase7/recovery/r4_cpu_compare.py --output "$ev/cpu-comparison.json"
# Stop on a nonzero exit; review numeric consistency and memory before any tuning.
```

On a fresh separate PowerShell after reviewing the above, use the existing R3 qualified private runtime file only if its local services and credentials remain valid. Read its public origin; ensure the same test port is free and use that value for `-Origin`. The R4 opt-in waits up to 900 s for full prewarm before submitting, writes actual readiness before/after each turn, and stops if retained readiness is false. New runs must not overwrite historical artifacts.

```powershell
$runDir = 'data/phase5/s4/real-20261220T055310136550Z'
$runtime = 'data/phase7/s2/recovery/r3-r3-matched-20261221T013800Z/private/runtime.json'
$origin = (Get-Content $runtime -Raw | ConvertFrom-Json).MAINTIDOC_WEB_ORIGIN
$stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
& scripts/phase7/recovery/Run-R1BValidation.ps1 -RuntimeEnvFile $runtime -RunDir $runDir -Origin $origin -RunId "r4-retention-$stamp" -R4Live -CasesFile 'data/phase7/s2/recovery/manifests/r4-retention-cases-v1.json' -Set @('MAINTIDOC_CPU_IDLE_SECONDS=1800','MAINTIDOC_OLLAMA_KEEP_ALIVE=30m','MAINTIDOC_STARTUP_PREWARM=1')
# Repeat on a clean owned host with a new run ID and r4-expiration-cases-v1.json.
```

Record actual 14 retained submissions, all correlation IDs, residency generations, `worker_created`/`model_loaded` counts, `MAINTIDOC_RESIDENCY` lines, native Ollama expiry, memory samples and separate cold vs warm query/rerank spans. Warm retained requests must all use prewarm-compatible CPU generation and have no unexplained reload. After a separate >1800-second expiry, expect `degraded` before the next request and bounded recovery (one replacement as needed). Record actual boundary timing relative to preceding request completion. The 36 minutes of retained gaps and separate 30-minute expiry gap alone require ~66 minutes; do not substitute simulated elapsed time for this confirmation. If credentials expire, record the interruption and repeat the affected case under fresh authorized session, not a changed security policy.

Further manual live checkpoints (unexecuted):

1. On the owned isolated startup verify ready and submit authorized text -> photograph (existing approved TEST_ONLY fixture) -> text, with actual final decisions/citations and model generations. CUDA handoff may temporarily unload Qwen and load visual models; the compatible CPU generation should survive unless an explicitly logged admission eviction occurs. Compare against R1–R3 behavior; no new quality claim based merely on terminal completion.
2. After normal warm text, identify the **owned** CPU worker from exact server parent PID and command line, or run the controlled test using only isolated owned process handles; terminate only that worker, observe degraded health before new input, submit one nominal question, assert a single new generation and return to ready. Do not terminate arbitrary Python or Ollama processes. Record any bounded failure.
3. On a separately launched owned server, stop gracefully using its own console (Ctrl+C), verify child exit and no stale ready, confirm GPU lock reusable and restart using a new evidence directory. The existing qualification runner's cleanup is forceful, so its termination alone is not proof of graceful shutdown. Check Qwen retention/reload, process private bytes, commit and page-fault deltas. Run native GPU allocator traces during photo; do not conflate device-level `nvidia-smi` with PyTorch allocation/reservation.
4. Safe low-memory admission: use existing R1-B `r1b-lowmem-cases-v1.json` with `-Set MAINTIDOC_MEMORY_HEADROOM_GB=8` (raising guard, not allocating memory), and if required the existing `r1b-unavailable-costs-v1.json` controlled conservative costs override per `R1B_STABILIZATION.md`; use only isolated TEST_ONLY runtime. Refusal must be explicit and bounded without model-reload storm or false ready. Do not claim a refusal if actual counters still admit full plan. Never exhaust memory, lower safeguards or alter pagefile.

## 7. Acceptance and next decision

| Acceptance check | R4 conclusion |
|---|---|
| Zero unexplained worker recreation during retained operation | PASS simulated; real 10+ questions and idle checks BLOCKED |
| Zero unnecessary weight reload/import | Code and simulated reuse verified; R4 actual load behavior BLOCKED |
| No uncontrolled memory growth | Bounded admission/retries tested; R4 model-worker telemetry and long-run growth BLOCKED |
| No false readiness | Simulated expiry/death/failed probe tests PASS; live readiness BLOCKED |
| No MODEL_UNAVAILABLE in qualified nominal runs | No qualifying R4 nominal model run |
| Stable authorized text/photo behavior | Local independent regression PASS; live transition/restart/failure BLOCKED |
| Cold and warm inference separated | Historical R1–R3 observations and R4 capture instrumented; R4 live times BLOCKED |
| CPU/storage comparison and approved asset integrity | Direct access denied; no promotion, no storage-health conclusion |

**Gate:** Awaiting Validation of local implementation. Full R4 acceptance is **not yet demonstrated**. Restore authorized access to D:/models (no model changes) and execute the pending live tests to qualify R4; retain historical failures. Do not start R5, merge or close P7-S2.


### Model-access recheck (2026-12-21 09:01:10 UTC)

After the owner reported turning on D:, PowerShell recognized the D: drive but gave no capacity/free-space values. Direct `Get-Item` and directory probes for all seven scoped model paths returned `UnauthorizedAccessException`; the read-only audit independently returned ACCESS_DENIED for all seven. New evidence: `data/phase7/s2/recovery/r4-local-20261221/asset-recheck-20261221T090110Z.json`. The drive being visible does not establish permission to read its assets from this workspace. No model execution or access-control bypass attempted. Live qualification remains blocked; owner may run the documented procedure in their own authorized PowerShell session.


### Owner host asset audit — 2026-12-21 09:04:53 UTC (CHG-0375)

Owner ran the scoped read-only script in their authorized host PowerShell. Saved receipt `data/phase7/s2/recovery/r4-host-audit-20261221-090453.json`, SHA-256 `a58c2a1a3030bcef50f5680b9d7eb43d856073968a4d8deb5b643631bb98aedb`; independently parsed and joined to the historical receipt in project workspace. 43/43 required files readable and resolved validly inside D:/models, 11,059,904,723 bytes (10.30 GiB). 27 MATCH against existing trusted expectations (including two OCR prefix checks); 16 OBSERVED_ONLY (four reranker support files and 12 multilingual CLIP files) lack independent expected hashes but all 43 actual SHA-256 digests equal the 2026-12-13 historical observed digests. No mismatches. Lock directory readable (metadata only, not ownership/lock behavior). BGE, CLIP, Qwen and OCR MATCH; reranker and multilingual CLIP CHECKED_WITH_OBSERVED_ONLY. Current asset evidence therefore supersedes the earlier all-denied host inventory, but the agent sandbox still denies direct D: access. This is continuity verification, not a new trusted manifest or native runtime compatibility proof.

Current audit read+hash BGE main weight 1.760 s, repeat 1.898 s (historical 27.292 s); reranker main weight 2.165 s (historical 26.971 s); multilingual CLIP main weight 0.498 s (historical 6.448 s); CLIP main weight 0.584 s (historical 6.677 s). Combined first file read+hash 10.169 s. Cache state unknown; these are not direct cold disk bandwidth measurements. Host counters at capture: available commit 35,150,671,872 bytes (32.74 GiB), available physical 19,318,620,160 bytes (17.99 GiB), GPU 626 MiB used. Existing model identity unchanged. See `r4-local-20261221/host-asset-receipt-comparison.json`. CPU comparison and actual live application qualification remain pending; execute from owner PowerShell. R4 remains Awaiting Validation.


### Owner host CPU comparison — CHG-0376 (2026-12-21)

All four arms completed in authorized owner PowerShell. Receipt `data/phase7/s2/recovery/r4-cpu-compare-20261221-090752.json`, SHA-256 `1dc9426604c61c3aa0653789c2e3e10fdee626facd55d2f5d1f97417b84b8c18`; summary `data/phase7/s2/recovery/r4-local-20261221/host-cpu-comparison-summary.json`. Identical fixed synthetic questions and candidates, model asset hashes bound, serial CPU workers, interop 1. First repetition is warm-up; each arm has eight measured warm encodings and eight measured warm rerank batches (12 candidates per batch).

| Threads / batch | Warm encode median s | Warm rerank median s | Rerank pairs/s | Peak private GiB | Min available commit GiB | Warm cache misses |
|---|---:|---:|---:|---:|---:|---:|
| 8 / 4 baseline | 0.1873 | 0.9829 | 12.21 | 7.371 | 24.912 | 0 |
| 4 / 4 candidate | 0.1801 | 0.7831 | 15.32 | 7.293 | 24.978 | 0 |
| 8 / 2 | 0.1805 | 1.0470 | 11.46 | 7.304 | 24.967 | 0 |
| 8 / 8 | 0.1825 | 0.9465 | 12.68 | 7.380 | 24.867 | 0 |

4 threads / batch 4 wins all four matched warm rerank case medians and two of four warm query case medians against 8/4. Overall median query latency -3.82%, median rerank -20.33%, throughput +25.52%. Query cosine >=0.9999999999997501 and max absolute difference 7.45e-8; reranker max difference 1.073e-6 and 12/12 identical rankings vs baseline. All 64 warm worker operations across arms had zero cache misses; each arm loaded BGE and reranker once during its cold/warm-up phase. Select **4 CPU threads, interop 1, rerank batch 4** as the reproducible *run-local* R4 qualification candidate. No production default changed pending authenticated full-model coexistence and longer rerank/live evidence. This synthetic comparison does not establish application response improvement or semantic correctness.

Cold import issue reproduced: the first 8/4 worker took 148.632 s for first BGE reply, including 76.079 s PyTorch import and 69.459 s model load; OS process creation itself 0.008 s. Subsequent cold workers' torch imports 1.628–1.768 s, BGE loads 7.461–7.564 s, first replies 9.596–9.780 s. At first reply, available commit 27.505 GiB and 1,637,380 cumulative process page faults; minimum during arm 24.912 GiB. Severe low commit was not observed at reply boundaries in this reproduction; owned benchmark workers were serial. Cumulative page faults include soft faults; no interval hard-fault/paging/disk telemetry during import, so exact OS-level root cause is still **not established**. Cache/OS warm-state and arm order can confound cold timing. Do not attribute the 148 s cold event to CPU threads: the first arm alone was cold. Do not attribute it to USB without direct time-correlated I/O. Ordinary measured warm operations did not repeat import/load. This is real CPU benchmark evidence, not full prewarm/reuse of authenticated R4 application with Qwen.

**Historical plan before CHG-0377** - authenticated host retention qualification. For the earlier R4 runner command add `MAINTIDOC_CPU_THREADS=4`, `MAINTIDOC_CPU_INTEROP_THREADS=1`, `MAINTIDOC_RERANK_BATCH_SIZE=4`, `MAINTIDOC_MEMORY_ADMISSION=measured` to its explicit `-Set` list; retain selected interactive documentary profile, 1800 s CPU idle and 30m Ollama retention. No model or other profile changes; real startup/photo/expiry/failure/restart/low-memory testing outstanding.


### Live retained-operation qualification — CHG-0377 (2026-12-21)

Owner ran authenticated `r4-retention-20261221T091538Z` (4 threads, interop 1, batch 4, 1800 s CPU retention, 30m Qwen native keep-alive). Browser completed 14/14 turns and reopened all 14; Playwright exit 0, stable runtime identity, 29/29 ready observations (startup and before/after each submission), full prewarm 59.866 s with one attempt. Real idle gaps 60/300/600/1200 s all passed. One CPU generation, 28 CPU worker operations (one creation and 27 reuses including prewarm operations), exactly two model load events (`bge`, `reranker`) during prewarm and zero subsequent misses/reloads. One Qwen cold load/14 further prepare reuses; native Qwen was ready for all sampled checks. No MODEL_UNAVAILABLE or turn execution errors. Raw browser, trace, lifecycle, memory and evaluator SHA-256 receipts in `data/phase7/s2/recovery/r4-local-20261221/host-retention-summary.json`.

Cold startup observed separately: PyTorch 1.646 s, BGE 8.225 s, reranker 33.440 s, Qwen load 3.836 s. Warm actual query encoding median 0.186 s (13 neural turns), warm reranking API median 12.165 s (7.130–25.476 s, varying candidates); median browser wall 26.310 s including physical-control refusal. Zero model loading seconds on warm replies; identity median ~7 ms. Thus live model residency passes on retained text questions, but end-to-end latency and answer quality are not qualified by this run. Strict evaluator 2 PASS / 6 FAIL / 6 pending independent review; known retrieval/semantic defects remain beyond R4. Browser 401 console event recorded (no failed turn); runtime drift false.

496 sampled memory points; minimum available commit 11,550.1 MiB, minimum physical availability 7,330.6 MiB, peak device usage 6,296/8,192 MiB. Single observed CPU model PID, warm private bytes bounded in sampled run; no unbounded growth seen over this 45-minute scope. Existing runner force-stops owned processes; graceful restart not proven. Actual expiration boundary, photo transition, controlled worker death/recovery, graceful restart and low-memory live admission remain pending. R4 Awaiting Validation, not fully qualified.

### Matched idle slowdown and remaining qualification - CHG-0378 (2026-12-21)

DERIVED / INDICATIVE, from the CHG-0377 authenticated run. The question hash and all ten ordered passage references and content hashes match across these five turns. See `data/phase7/s2/recovery/r4-local-20261221/retained-matched-inputs.json` for input and source file hashes.

| Gap | Browser seconds | Reranker API seconds | Reranker load seconds |
|---|---:|---:|---:|
| Warm | 26.05 | 12.818 | 0 |
| 1 min | 25.94 | 12.101 | 0 |
| 5 min | 45.66 | 25.175 | 0 |
| 10 min | 47.51 | 25.476 | 0 |
| 20 min | 47.67 | 25.453 | 0 |

The 5-minute case adds 19.61 seconds overall, including 12.357 seconds in reranking. This isolates one contributor. The trace does not establish Windows core placement, power state, hard paging or storage as its cause. Each interval has only one observation and later gaps occurred later in the same session.

PROPOSED / BENCHMARK_HYPOTHESIS. `MAINTIDOC_CPU_SCHEDULING=performance` requests Windows default CPU sets on the CPU model process before torch import. It selects one available logical processor per highest-class physical core on hybrid CPUs. Unsupported topology, insufficient unparked cores or a rejected call leave Windows defaults intact and the trial cannot qualify. A disposable process accepted four selected cores. Actual thread placement and a latency benefit remain unproven. Remove the variable to revert. Worker fingerprints include the opt-in selection. Production defaults, headroom and weights are unchanged.

Numeric deltas cover torch import, primary asset loading and inference. CPU seconds are process-wide. Process read bytes can include cache hits and miss mapped page traffic. Page faults include soft faults. Count these separately from elapsed time. The existing inference API clock also includes final garbage collection.

#### Owner-host execution

Use the same four running local TEST_ONLY containers, D: model store and free loopback port 18506 as CHG-0377. From the repository run `./scripts/phase7/recovery/Run-R4Remaining.ps1`. Use `-PlanOnly` for fixture preparation or `-Scenarios recovery,photo,low-memory,expiry` to select individual checks. For a fresh comparison run baseline and performance together, in that order. See CHG-0379 for timing-only recovery. The full run includes 40 minutes 10 seconds of deliberate idle time plus startup and execution. Keep Windows awake and leave the test application alone. Console updates report each submission and idle time remaining every minute.

- Baseline and performance use the same 4/1/4 CPU profile, frozen question, warm turn, 300-second gap and immediate repeat. Require equal ordered candidate hashes within and across runs. Compare warm and post-idle measures in `idle-comparison.json`. A technical pass alone cannot promote scheduling policy.
- Recovery terminates only an idle CPU child held by the test server. Require degraded readiness, one replacement and successful reuse. Photo uses the hash-checked authorized control between text turns. Low-memory raises only the estimated torch cost in an isolated file to 65536 MiB, requires unavailable and RESOURCE_LIMIT and allocates no artificial pressure.
- Expiry waits 1810 seconds against the 1800-second CPU policy, checks degraded readiness, one idle eviction, one replacement and reuse. Simulated timer tests cover the exact boundary. Each scenario uses a fresh isolated session database and server. The stop receipt checks owned worker handles and the local Ollama retention flag after the unload request. This flag alone does not prove native VRAM reclamation.
- Review each `data/phase7/s2/recovery/r4-check-<UTC>-<scenario>/r4-verification.json`, the browser record, evaluation, server log, memory timeline and stop receipt. Do not share the private runtime or credentials. Technical verdicts exclude semantic acceptance. Preserve incomplete attempts and use a new prefix for retries.

Local verification in `data/phase7/s2/recovery/r4-local-20261221/` includes initial `scheduling-a.xml` with two visual measurement contract failures. Scoping load deltas to primary misses restored that contract. Final `scheduling-d.xml` records 221 targeted passes including a real disposable child death, fixture checks and synthetic evidence rejection for false readiness, missing capture and warm reload. PowerShell parsing, plan preparation and local Playwright discovery passed. The workspace live preflight stopped on access denial to the D: BGE weight before server launch. The six new scenarios have no live verdict here. R4 remains Awaiting Validation. R5 is closed to implementation.

### Windows PowerShell shutdown and partial baseline - CHG-0379 (2026-12-21)

DERIVED / INDICATIVE. The original owner-host attempt `r4-check-20261221T103134Z-baseline` stopped during post-processing. No subsequent scenario ran. The raw files are unchanged. The reanalysis in `data/phase7/s2/recovery/r4-local-20261221/launch-e-baseline-timing.json` includes source hashes. The evaluation replay from a separate copy found SMOKE_ONLY_PASS and four pending independent answer reviews. All four turns reopened, runtime identity was stable, one CPU worker loaded BGE and reranker once each, no warm reloads. The timing comparison covers the same ordered ten passages as CHG-0378.

| Case | Browser seconds | Reranker API seconds |
|---|---:|---:|
| Settle | 26.10 | 12.515 |
| Warm | 26.07 | 12.486 |
| After 300 seconds | 29.70 | 11.548 |
| Immediate repeat | 25.49 | 12.073 |

The earlier reranking slowdown did not recur in this trial. Prewarm took 303.001 s. Qwen loading took 93.234 s, torch import 105.987 s (2.172 CPU s), BGE loading 60.898 s and reranker loading 30.645 s. The cause of the import wait remains undetermined.

The sampler identified launcher 12788 and its child application 27424. The latter emitted Ollama unload, explicit CPU release and worker released events and a successful stop receipt. Neither PID was still present at inspection. The old launcher did not record its actual exit code. Windows PowerShell 5.1 reproduced a null ExitCode when the process handle was first accessed after exit. The old guard treated null as failure. Retaining the handle before waiting correctly distinguished zero and seven. Future runs record launcher and sampler outcomes in `process-exit.json` and check the independent shutdown receipt. A missing or nonzero code blocks a clean verdict.

The original memory timeline contains only two startup samples and no terminal record. The reason sampling stopped was not captured. Added sampler stderr, per-process counter validation, recorded transient errors, a final marker and mandatory completeness checks. The original baseline remains incomplete for process exit and memory. It can supply timing only. Windows PowerShell 5.1 standalone sampler smoke recorded six samples including final and exited zero. The launch guard accepted a disposable zero exit and rejected seven. 226 targeted tests passed in `launch-e.xml`.

From owner PowerShell run `./scripts/phase7/recovery/Run-R4Remaining.ps1 -TimingBaseline r4-check-20261221T103134Z` with D: and local infrastructure up. The runner imports baseline timings into a new plan, verifies the question and ordered candidate hashes, and runs performance, recovery, photo, low-memory and expiry. It preserves any prior limitations in the comparison. The five scenarios include 35 minutes 10 seconds of planned idle time. A full rerun without the switch is needed only for a fresh baseline with continuous process sampling and an exit code. This workspace still receives access denied at the BGE path. No live scheduling benefit or full R4 pass is claimed.

### Final host residency qualification - CHG-0380 (2026-12-21)

Owner run `r4-check-20261221T105247Z` completed all five remaining isolated scenarios. Re-executed each evidence verifier against its original local files and reproduced the five PASS verdicts. Source hashes, process exits, timings, readiness, lifecycle counts, and memory minima are consolidated in `data/phase7/s2/recovery/r4-local-20261221/host-remaining-summary.json` (SHA-256 `1a75536aadb412b8e6979fafa6d3198f3a02cb64d15570710938dd3bf49a23e0`). All five distinct application PIDs recorded zero launcher/sampler exit codes and owned worker release receipts. 780 memory samples, all five final markers present. This qualifies restart of the isolated application and graceful owned-worker shutdown; Ollama unload acknowledgement alone is insufficient to prove native VRAM reclamation.

| Scenario | Technical verdict | Observations |
|---|---|---|
| Performance | PASS | 4/4 completed and reopened. One CPU generation, one initial BGE and reranker load each. All nine sampled readiness observations ready. 5-minute idle retained. |
| Controlled recovery | PASS | 3/3 completed and reopened. One intentional worker death, degraded before next request, exactly one replacement, ready restored and subsequent reuse. 64.14 s recovery turn; 47.76 s subsequent turn. |
| Photo transition | PASS runtime only | 3/3 completed and reopened. One CPU generation with retained BGE/reranker. CUDA BGE/CLIP/multilingual CLIP load and Qwen handoff observed. Photo returned clarification, readiness degraded with Qwen absent, subsequent text returned to ready. Photo quality FAIL (UNEXPECTED_ABSTENTION), 303.31 s. |
| Low-memory admission | PASS | Synthetic accounting-only refusal (estimated cost elevated, no artificial physical allocation). Unavailable before/after, expected RESOURCE_LIMIT in 1.0 s. No CPU worker created; Qwen was loaded during startup before CPU refusal, then unload acknowledged. Generic correctness evaluator labels the intentional refusal FAIL; this is the expected admission outcome. |
| Expiration | PASS | Actual 1810-second idle gap. Degraded with Qwen absent at next submission. One idle eviction, one replacement CPU generation, Qwen reload, subsequent ready and reuse. 341.91 s recovery turn; 32.62 s next warm turn. |

There were 13/13 nominal completed/reopened turns across the five scenarios plus one expected controlled refusal, with stable runtime identity and zero MODEL_UNAVAILABLE. Six CPU worker creations total: four initial workers in nominal scenario startups and two explained replacements (death and expiry). No unexpected CPU recreation or initial-weight reload during retained warm text operation. Combined with CHG-0377, real 1/5/10/20 minute retention and the 30-minute expiry boundary are confirmed. Visual runtime transitioned successfully but semantic photo behavior is not qualified.

| Scenario | Minimum free commit MiB | Minimum free physical MiB | Peak device usage MiB | Prewarm seconds |
|---|---:|---:|---:|---:|
| Performance | 5827.1 | 4606.0 | 6391 | 247.65 |
| Recovery | 6288.1 | 5575.3 | 6321 | 289.16 |
| Photo | 3095.8 | 993.9 | 6583 | 133.43 |
| Controlled refusal | 10205.4 | 9824.3 | 6409 | 84.77 |
| Expiry | 4520.3 | 6669.7 | 6672 | 185.22 |

Observed commit remains positive, including substantial photo pressure (less than 1 GiB free physical RAM; 15,592.7 MiB peak private model-worker memory). No provision for reducing memory-protection thresholds. Sampled device usage is whole-GPU usage and does not identify allocated/reserved tensors. No uncontrolled growth observed in the tested scope; these finite trials do not prove arbitrary workload stability.

Matched scheduling comparison using the earlier timing-only baseline with incomplete baseline exit/memory history:

| Metric | OS default | Performance CPU sets |
|---|---:|---:|
| Warm rerank median (s) | 12.279 | 13.669 |
| Rerank after 300 s (s) | 11.548 | 13.088 |
| End-to-end after 300 s (s) | 29.70 | 31.30 |

Performance placement was actually requested and four cores accepted, but no benefit was measured: warm reranking about 11.3% slower. It remains opt-in only. Select the reproducible tested run profile of 4 CPU threads, interop 1, rerank batch 4, OS default scheduling, CPU idle 1800 seconds, Qwen keep-alive 30m, measured admission, and startup prewarm. Do not lower memory protections, force additional GPU residency, or promote the experimental placement. Production defaults have not been changed by this decision. Host state varied between non-randomized runs, so placement is not established as the cause of the difference.

The core residency, recovery, truthful readiness, and safe refusal objectives are met in tested scope. Cold startup (including variable import and storage access), cold photo and expiration recovery remain expensive. The prior 14-turn warm residency median 26.310 s is above the owner latency objective, and correctness is not qualified (including the documented photo failure). Asset audit limitations from CHG-0375 remain, including observed-only HF hashes; no new direct D: verification by this workspace. Preserve earlier incomplete baseline and historical failures. 226 targeted tests are the CHG-0379 result; no new code or model changes in this review. Recommend **R4 technical acceptance with limitations**, subject to explicit owner validation. Any full quality/latency claim is withheld. No R5 implementation started.

### Human acceptance - CHG-0381 (2026-12-21)

Owner exact approval: `ACCEPT R4`. R4 is accepted in the technical scope presented in CHG-0380. The acceptance binds the evidence hashes in `data/phase7/s2/recovery/r4-acceptance.json`. All historical incomplete and failed outcomes and residual latency, answer-quality, memory-pressure and asset-trust limitations remain recorded. No additional tests or model executions performed for acceptance. No change to application code, model assets or defaults. R5 is next pending explicit stage authorization. P7-S2 remains open.

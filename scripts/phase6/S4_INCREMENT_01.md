# P6-S4 — Increment 01 · Persistent Model Lifecycle

## LEARN

The owner authorized this increment on 2026-12-10. The local runtime design is derived from the latency target and evaluation requirements (specification §10, pp. 7–8). The worker lifecycle is a local engineering decision. The model selection, inference precision and retrieval parameters follow the existing P6-S4 evaluation.

The reference is `data/phase6/s4/pilot-20261210T110547590177Z/`. Its Searchline fixture measured 82.547 s for the query worker and 9.313 s for the rerank worker. The three completed simple requests had a median of 147.551 s. The historical worker durations combine multiple operations and cannot serve as component timings.

The worker currently caches weights within its process, while request-level teardown discards that cache. Image preprocessing reloads the CLIP processor. Retain CPU weights and processors in one process per service runtime. Keep one model on the device at a time and move it back before releasing the existing GPU lock. Synchronize CUDA at the timing boundaries to measure completed work. Retaining a CUDA process can still cost VRAM even when all model tensors are on the CPU. Verify VLM coexistence on the 8 GiB workstation before acceptance.

Bind the cache to the verified model manifest, model paths and pinned versions. Recreate the process when its runtime configuration changes or a call fails. The request ends on failure and the next admitted call starts clean. The persistent cache is limited to model and processor objects. Authorization, quotas, request data, passages and results remain scoped to the calling request.

## BUILD

- The service reuses a serialized offline subprocess across GPU sessions. Requests and responses carry a correlation identifier. On failure, the parent retires the helper and preserves the original error. The next admitted request can start a fresh process. Changing interpreter, library path, runtime versions or private execution mode also retires the helper.
- The worker checks the manifest stamp and resolved asset paths and file metadata before reuse. It retains BGE-M3, CLIP text and image weights, the original reranker and the CLIP processor on the host. Model parameters and buffers return to CPU before the worker releases the shared file lock. The database GPU lock and per-request authorization, minimization and budget calls stay in the existing service flow.
- Input preprocessing occurs on the CPU. Inputs and weights transfer to CUDA for computation, and outputs and weights return to the host. The reranker processes up to four passage pairs per batch, as before. Synchronization at the boundaries makes the reported times reflect completed CUDA work. One model is active at a time, an explicit memory tradeoff for the 8 GiB card.
- `model_loading_seconds` and `processor_loading_seconds` measure CPU asset construction on cache misses. `h2d_seconds` and `d2h_seconds` include weights and input/output tensors. `gpu_compute_seconds` is synchronized elapsed time and includes host launch overhead. `seconds` covers the locked worker stage, `worker_seconds` includes preparation and file-lock wait, and `total_seconds` adds the parent dispatch, process creation when needed and IPC. `wall_seconds` measures the entire pilot request. Cache hit/miss lists and `worker_reused` distinguish a warm process from a warm model. Idle and peak counters report the PyTorch allocator, which excludes the CUDA driver context.

## TEST and REVIEW · 2026-12-10

| Check | Observed result |
|---|---|
| Targeted assistant, corpus, web, governance, security and observability tests | 195 passed in 25.30 s. One Qdrant version-check warning. The suite includes an actual subprocess pipe test and simulated cache, recovery and private-mode checks. |
| Historical Searchline text, RTX 3070 Laptop GPU | Query 82.547 s, rerank 9.313 s, end-to-end 342.437 s. |
| Historical Honeywell image, same device | Query 24.281 s, rerank 38.922 s, end-to-end 155.196 s. |
| New cold/warm comparison | Both attempts stopped at preflight with `weights: ACCESS_DENIED`. All three stores were reachable. No candidate inference, latency or speedup was measured. |
| Live acceptance | Pending model output and citation checks, cold/warm evidence, CLIP reuse on the image fixture, and retained CUDA-context coexistence with Ollama on the laptop. |

The historical values come from the [baseline review](../../data/phase6/s4/pilot-20261210T110547590177Z/review.json) and its [Searchline](../../data/phase6/s4/pilot-20261210T110547590177Z/text-searchline-text_only.json) and [Honeywell image](../../data/phase6/s4/pilot-20261210T110547590177Z/visual-honeywell-image.json) case files. The two preflights are [12:03 UTC](../../data/phase6/s4/increment-01-20261210T120312747915Z/preflight.json) and [12:05 UTC](../../data/phase6/s4/increment-01-20261210T120520345310Z/preflight.json).

```powershell
$env:PYTHONPATH="$PWD\src"
$env:PYTHONUTF8='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q tests/test_assistant_runtime.py tests/test_corpus.py tests/test_assistant.py tests/test_security_consolidation.py tests/test_security_governance.py tests/test_security_web.py tests/test_observability.py
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --start-stores --lifecycle-repetitions 2
```

The comparison uses the original Searchline text and Honeywell image fixtures. Cold trials restart the helper before each request. Warm trials follow a priming pass with both fixtures. This is a process-cold comparison with the operating-system file cache left in place. Compare the timings and cache evidence by fixture, review the resulting citations, and inspect allocator and VLM residency on the real device. A small paired comparison does not qualify the specification's p95 target.

**Status** · Implemented with targeted tests passing. Review is blocked on access to the local weights for live verification. Increment 02 awaits owner approval after this review.

## Recovery review — 2026-12-10

| Evidence | Observation |
|---|---|
| [Reference review](../../data/phase6/s4/pilot-20261210T110547590177Z/review.json) | 6/6 completed. Review SHA-256 `6202c1444efc1d962527918324853c1c318d574a834b006d4c3b100435489dff`. |
| [Failed candidate](../../data/phase6/s4/increment-01-20261210T145708901307Z/review.json) | 0/10 completed. All returned `STAGE_FAILED`. Its preflight verified the original reranker weights and reached all three stores. Review SHA-256 `425e26697e22a37105fe692b44c0a721d8729199d55abe05289b4d5c38f0923f`. |
| Single Searchline reproduction attempt | `PermissionError` at `runtime_configuration` in the worker client, before the worker started. The exact inference exception from the failed candidate is still unknown. |
| [Corrected smoke preflight](../../data/phase6/s4/increment-01-20261210T151642096642Z/preflight.json) | Access to weights denied. PostgreSQL, MinIO, Qdrant and the Docker engine were unreachable in the recovery session. |
| Targeted regression | 247 tests passed in 26.32 s, with one Qdrant version-check warning. Tests cover the inference API calls with doubles, protocol correlation, diagnostic propagation through the real graph and early stop. |

The candidate used `model.tokenize()`, direct forward and manual `truncate_dim` handling for text. It also duplicated CrossEncoder tokenization, forward and activation. The worker converted unexpected exceptions to `ENCODING_FAILED` and sent only that code in the correlated reply. The parent converted it to an `IngestionError` and retired the process. `ScopedApp` passed the exception through. LangGraph's retrieval node mapped the code to `STAGE_FAILED`, and `ask_workflow` re-raised that code. The historical reports cannot identify which operation failed. Protocol, lock, placement, synchronization and model identity errors must be distinguished by reproduction.

The recovery restores `SentenceTransformer.encode(normalize_embeddings=True)` and `CrossEncoder.predict(batch_size=4)` from the reference path. CLIP image extraction keeps the baseline image-feature and normalization operations and reuses the processor. Model identity and pinned runtime checks, CPU caches, GPU locks and request controls stay in the existing paths. The operator pilot can capture one allowlisted diagnostic per case with operation, exception class and safe error code. The public graph response still exposes the existing error code. Exception messages, paths, tracebacks, questions, passages, images and credentials are excluded from the diagnostic.

For recovery timings, `h2d_seconds` and `d2h_seconds` measure synchronized model weight placement. `inference_api_seconds` covers preprocessing, inference, internal input/output transfers, conversion and synchronization. It supersedes the candidate's `gpu_compute_seconds` field and is aggregate wall time for the worker stage's inference calls. `total_seconds` includes worker dispatch and IPC, and `wall_seconds` covers the full request. Idle allocator observations exclude the driver context.

Run the archived candidate from a PowerShell session with access to the local runtime. The probe keeps the normal authorized Searchline workflow, runtime configuration and GPU locks, and writes one case to a fresh result directory.

```powershell
.\.venv\Scripts\python.exe -B scratch/p6-s4-recovery/reproduce_candidate.py
```

The corrected smoke runs Searchline text followed by Honeywell image once. Searchline must produce quoted evidence and a measured Ollama GPU residency. The second request checks reuse of the worker that was alive during generation and exercises both CLIP encoders. Authorized retrieval checks vector dimensions and unit norm against the index contract. The image fixture may return a safe clarification, as the reference did. Run only the smoke, or let the one-repetition comparison run its own smoke gate. The comparison saves the failed case and stops before scheduling subsequent cases or repetitions. A blocked smoke produces zero timed trials.

```powershell
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --start-stores --lifecycle-smoke
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --start-stores --lifecycle-repetitions 1
```

**Recovery status** — Corrective implementation and offline verification only. Live embedding, reranker and CLIP outputs, CUDA-context coexistence with Ollama, and cold/warm timings are pending. P6-S4 remains open.

### Owner run after recovery

The [archived candidate replay](../../data/phase6/s4/increment-01-candidate-reproduction-20261210T152521033594Z/review.json) reproduced Searchline's `STAGE_FAILED` in 33.9 s on the installed runtime. The sanitized diagnostic identified `AttributeError` in `input_to_cuda`, the manual move of tokenized input to CUDA and its synchronization. The evidence identifies the stage and exception class. The failing attribute is unknown.

Both corrected smoke cases completed on the RTX 3070 Laptop GPU and were rechecked against the runner's smoke criteria. [Searchline](../../data/phase6/s4/increment-01-20261210T152603732985Z/smoke/text-searchline-text_only.json) returned a cited answer in 212.0 s, and Ollama reported 4,963,811,982 bytes of GPU residency while the worker remained live. [Honeywell](../../data/phase6/s4/increment-01-20261210T152603732985Z/smoke/visual-honeywell-image.json) exercised both CLIP encoders and the image processor, hit the BGE and reranker caches in the same worker, and returned a clarification in 199.5 s. Authorized retrieval checked that the embeddings were finite, normalized and compatible with the index dimensions.

The owner reported that the laptop shut down. The run contains both completed smoke reports and the first cold trial directory. It contains no completed cold trial or final benchmark report. Keep the smoke reports as live recovery evidence. A paired cold/warm timing after shutdown requires a fresh process and a new run. P6-S4 remains open.

### Quick CUDA benchmark

```powershell
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --start-stores --lifecycle-quick
```

The short command sends the same fixed Searchline question, Honeywell image and two test passages through BGE, CLIP and the reranker once cold and once warm. It writes each finished trial immediately, checks the cache state, and stops on failure. It uses the authorized index for the model manifest and preserves the shared GPU locks and request budgets. The scope is the CUDA worker, so these timings cannot be compared directly with the historical end-to-end response times.

The 20 targeted runtime tests passed, including the paired-fixture and early-stop checks. The [local quick preflight](../../data/phase6/s4/increment-01-quick-20261210T154336426974Z/preflight.json) stopped before inference because the model drive and local services were inaccessible from the development session.

The [owner's completed benchmark](../../data/phase6/s4/increment-01-quick-20261210T154448447383Z/review.json) returned `BENCHMARK_COMPLETE` on the RTX 3070 Laptop GPU. Both trials ran without CPU fallback.

| Metric | Cold | Warm |
|---|---:|---:|
| Wall time for the quick benchmark trial | 36.77 s | 2.48 s |
| Model and processor loading | 24.53 s | 0.00 s |
| Model transfers to and from CUDA | 2.48 s | 2.19 s |

The warm trial reused the process and recorded cache hits for BGE, both CLIP models, the CLIP processor and the reranker, with zero cache misses. The observed trial latency fell by 93.3%, a 14.8× speedup for one paired worker-only measurement. The cold trial also includes initial setup and worker startup. This run supplies the cold/warm evidence for Increment 01. End-to-end latency and p95 remain outside the scope of this measurement. P6-S4 remains open pending owner review.

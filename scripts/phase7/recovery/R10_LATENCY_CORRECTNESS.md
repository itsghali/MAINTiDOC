# R10 — Latency and correctness fixes (P7-S2)

**Status:** **Implemented and tested offline. Live Web qualification pending on the owner host** (`CHG-0394`, 2026-12-21). P7-S2 stays open and P7-S3 has not started. Nothing has been committed, pushed or merged.

## Owner decisions (2026-12-21, this session)

| Question | Owner answer |
| --- | --- |
| GPU exclusivity | « Yes, enforce (Recommended) » |
| Reranker placement | « CUDA fp16 + depth 40 (Recommended) » |
| Active corpus | « Switch active to B (Recommended) » |
| Critic | « Keep critic always (Recommended) » |

Models now live under `C:\models` (owner). `MAINTIDOC_MODEL_ROOT` defaults to `C:/models`.

## Diagnosis (from existing traces, no new live run)

| Finding | Evidence |
| --- | --- |
| **The VLM ran about 7× slower in the R6 Web run.** Qwen decoded at **7.8 tok/s** (96 tokens in 12.26 s), against **52.8 tok/s** in R4 (218 tokens in 4.13 s). As a result `answer.generate` had a median of 19.9 s and `answer.verify` 7.3 s. A non-owned `ollama.exe` (parent outside the server) held the runner. `size_vram` still reported full GPU residency, so the guard could not see the slowdown. | `r6-authenticated-frozen/combined-traces.jsonl` (`ollama.generate` metadata); `r4-retention-20261221T091538Z` |
| **The CPU fp32 reranker** took a median of **12.17 s** per warm Web turn (7.1–25.5 s) in R4 and 3.2 s in R6. | `r4-local-20261221/host-retention-summary.json`; R6 spans |
| **The R6/R7/R9 correctness evidence used the generic route** (`generic-comparison` profile, `CANDIDATE_GENERIC_RANKING`) on corpus **B**. The Web launcher served `interactive` on corpus **A**. | `r6-authenticated-frozen/runtime-config-public.json`; `r7_evaluate.py`; `r9_compare.py capture` |
| **The RAID and orange rows** sat at fused ranks 18 and 43, outside the rerank windows. **`Q19_proc`** stopped after 1 of 5 steps. | R2 / R9 reports |

## Changes

1. **GPU exclusivity and token-rate guard**
   - `scripts/phase3/start_maintidoc.ps1` stops stray `ollama app` / `ollama` / `llama-server` processes before the server starts. It logs the GPU state (pstate and clocks), warns when the laptop is on battery, and refuses to start if other programs already use more than 2048 MiB of VRAM. The limit is set by `MAINTIDOC_GPU_FOREIGN_LIMIT_MIB`; `MAINTIDOC_GPU_EXCLUSIVE=0` only warns.
   - `assistant_service.timed_chat` records `eval_tokens_per_second` for each Ollama call. Below 25 tok/s it emits a `MAINTIDOC_RESIDENCY gpu_degraded` event and a `MAINTIDOC_GPU_DEGRADED` stderr line.
   - The prewarm runs a 64-token probe (`MAINTIDOC_GPU_RATE`).
2. **Reranker on CUDA fp16, resident in the persistent text worker**
   - New setting `MAINTIDOC_RERANK_DEVICE` (`cpu_fp32` | `cuda_fp16`). It is stamped into the worker configuration only when it is not the default.
   - BGE-M3 and CLIP-text stay on CPU FP32; only the cross-encoder moves.
   - The R9-B lean loader (`worker.LeanCudaReranker`) puts fp16 weights straight on CUDA with cuDNN disabled.
   - The GPU copy is used only when at least 1.5 GiB of VRAM is free **and** the commit admission passes. The new `reranker_cuda` cost is 3200/256/256 MiB, because WDDM charges VRAM to system commit (CHG-0391). Otherwise the validated CPU FP32 copy loads, with `rerank_fallback_cpu=true`. A fallback copy moves back to the GPU once VRAM is free.
   - The CUDA photo worker is unchanged.
3. **Rerank depth 40**
   - In `interactive`: `MAINTIDOC_R2_RERANK_DEPTH=40`.
   - In `generic-comparison`, the deep route takes `MAINTIDOC_GENERIC_RERANK_DEPTH=40` (12 / 24 / 40). The fast, narrow and normal routes keep their calibrated bounds.
4. **Production profile = generic route.** The launcher defaults `MAINTIDOC_DOCUMENTARY_PROFILE=generic-comparison`, the route that carries the R6/R7 fixes. Revert with `$env:MAINTIDOC_DOCUMENTARY_PROFILE='interactive'`.
5. **Corpus B**
   - `manual_processing.structural_extraction()` (`MAINTIDOC_STRUCTURAL_EXTRACTION`, default `1`) builds new generations with the exact R5 arm-B configuration.
   - `promote_structural.py` rebuilds every indexed manual of the UI store as a new generation. Activation happens only after both stores and source authority are verified. The script checks the denied-principal refusal and records the before/after pointers.
   - `--rollback` re-verifies and re-activates the previous indexes. Nothing is deleted.
6. **Procedure completion.** If the bounded regeneration still leaves a numbered procedure incomplete, the missing steps are appended as **byte-exact extractive claims**. They come from the single cited source that already backs a critic-supported claim. Ambiguous lists (duplicate numbers, gaps) are skipped. `validate_answer` rechecks every quote. No extra model call is made.
7. **Regression hygiene**
   - `ingestion/worker.extract` reads `schema_revision` lazily, which fixes the 2 S6 security tests.
   - `tests/conftest.py` and `test_security_governance.py` follow the configured model root instead of `D:/models`.

## Offline verification

- `tests/test_r10_latency_correctness.py`: 10 passed.
- Full regression (`data/phase7/s2/recovery/r10/pytest-full.xml`): **1,711 passed, 5 failed, 1 skipped, 87 errors**. The errors and 2 of the failures are live-stack tests run without stores; they are now collected because `C:\models` is readable. The other 3 failures predate R10.
- **Reranker parity on the 17 frozen R9 inputs, through the production `predict_rerank_scores` path** (`data/phase7/s2/recovery/r10/rerank-parity.json`):

  | Metric | Result |
  | --- | --- |
  | Top-1 agreement | 17/17 |
  | Max absolute score difference | 0.00091 |
  | Median per request, CPU fp32 | 2.471 s |
  | Median per request, CUDA fp16 | 0.119 s (×21) |
  | 40 long pairs on GPU | 0.567 s |
  | GPU allocated | 1,083 MiB (peak 1,101 MiB) |
  | Load time, CPU / GPU | 6.66 s / 3.79 s |

## Owner-host procedure (live)

```powershell
# 1. Stop the MAINTiDOC web app. Keep the Docker stores running.
$env:PYTHONPATH = "src;scripts/phase1;scripts/phase7/recovery"
.venv/Scripts/python.exe scripts/phase7/recovery/promote_structural.py --dry-run
.venv/Scripts/python.exe scripts/phase7/recovery/promote_structural.py      # corpus A -> B
# 2. Start normally (AC power, other GPU apps closed)
./scripts/phase3/start_maintidoc.ps1
# 3. Qualification: R1-B launcher with r1b-live-cases-v1 and the R7 18+4 manifests
```

Accept the result only if all of the following hold:
- every warm call runs at 45 tok/s or more;
- the rerank median is below 0.3 s;
- RAID and orange are answered correctly;
- `Q19_proc` covers at least 4 of 5 steps;
- there are 0 hallucinations;
- warm P50 and P95 are reported.

## Expected effect and residual limits

- A warm Web turn should take **about 9–12 s** instead of 26–41 s: retrieval about 1.5–3 s, generation about 3 s, critic about 1.4 s, plus auth/integrity overhead. That is a projection, not a measurement. The ≤7 s P50 target may still be missed, mainly because of the MinIO integrity re-hashing that R3 kept for security.
- On hosts with commit pressure (WSL/Docker/IDE, CHG-0391), the GPU reranker can be refused admission and fall back to the CPU. The trace shows the fallback through `rerank_device`.
- The photo turn (CLIP on GPU beside Qwen and the reranker) has not been tested live. VRAM is tight, about 7.5 GB of 8.
- Depth 40 and generic-profile promotion change the evidence selection, so live requalification is required.
- Three failures remain from earlier changes in the working tree, unrelated to R10: `test_live_workflow` diagnostic code, `test_request_service_bindings`, `test_runtime_integration`. The live-stack tests (87 errors, 2 failures) need the Docker stores.

# R2/R4 runtime attribution — 2026-12-20

**Status:** diagnostic only. R2–R8 implementation is authorized by CHG-0353; final P7-S2 acceptance remains human. This report does not qualify a new result or alter historical verdicts.

## Comparable evidence

| Authenticated R1-B run | Warm turns | Warm p50 / p95 / max | Correctness | Minimum free commit |
| --- | ---: | --- | --- | ---: |
| `r1b-live-20261220T121545Z` | 10 | 33.765 / 46.780 / 47.770 s | 5 FAIL, 5 pending independent review, 2 PASS | 5,187 MiB |
| `r1b-live2-20261220T130020Z` | 10 | 26.835 / 42.666 / 45.650 s | 5 FAIL, 5 pending independent review, 2 PASS | 4,647 MiB |
| `r1b-live3-20261220T140019Z` | 10 | 33.150 / 42.947 / 46.120 s | 5 FAIL, 5 pending independent review, 2 PASS; one model/retrieval failure after idle pressure | 2,178 MiB |

Sources: each run's `summary.json`, `combined-traces.jsonl`; run 3 `idle-failure-analysis.txt` under `data/phase7/s2/recovery/`. The run 3 idle refusal followed about 1.1 GiB of external commit consumption. Optional-model eviction exists in current `cpu_worker.admit_inference()` and passed local unit tests, but no `r1b-live4-*` evidence directory was found here; no live fix claim follows.

## R2 configuration parity

The historical P6 direct replay (`data/phase7/s2/p6-replay/metrics-candidate-p7s2.json`) reported p50 9.651 s and p95 13.679 s for 50 questions, with independent semantic review pending. `scripts/phase6/run_p6s4_qualification.py` sets `MAINTIDOC_GENERIC_PREVIEW=1`, enabling generic ranking, compact documentary handling and linked quotes in `scripts/phase1/assistant_service.py`. `scripts/phase5/serve_s2.py` does not set that preview flag. Both launch paths select optimized assistant runtime, candidate retrieval, text-first mode, request reuse and parallel source reads. The direct replay also lacks the authenticated web/IdP/browser path and uses its own frozen corpus and evaluation profile. Thus its latency is not a parity measurement for the R1-B web run.

Before comparing web with direct replay, freeze and record: code and prompt hashes; model digests/versions; index and document manifests; effective runtime flags; retrieval pool and representation; token budgets; prewarm/residency; request policy; exact question set. Preserve separate web overhead and direct workflow timings.

## R4 measured bottleneck

In run 2 raw traces, six live `retrieval.rerank` spans: candidate counts `10, 15, 10, 10, 10, 10`; durations `10.464, 8.190, 12.716, 7.222, 11.498, 12.668` s. The additional 3.575 s span is startup prewarm with one candidate. Matching warm `runtime.worker_reply` spans spend nearly all time in `inference_api_seconds` (for example 10.443/10.424 s and 12.694/12.675 s). Warm query encoding takes about 0.19–0.23 s. Pipe framing and worker identity checks are negligible in these spans. No duplicate rerank call or model reload was observed for these turns. Candidate selection and pair content require review before a pool-size change; a fast but evidence-poor rerank is not a quality pass.

The same trace contains 203 `request.service_construct` spans (median 278 ms), 290 `auth.session_resolve` spans (median 514 ms), and 824 `request.integrity_pdf` spans (median below 1 ms, max 182 ms). These counts are whole-run spans, not per-turn additive latency; R3 owns their request-local analysis.

The first isolated five-case R2 smoke (`r2-qualification-smoke-20261220`) had 9,774.8 MiB free commit at preflight and a staged plan. The reranker later refused load under measured admission (`RESOURCE_LIMIT`, `commit_admission`); the run stopped without latency or answer-quality verdict. Existing Ollama residency was left untouched. The result establishes insufficient memory for that setup, not a quota-policy failure or a new application regression.

## Bounded lead-run experiment

When memory preflight admits full residency with documented headroom, the lead can compare the existing reranker batch setting 4 with 2, then 8 only if admission remains safe. Use an isolated runtime and the same frozen questions, model assets, corpus, candidate IDs, prompts and budgets. Run one configuration at a time. Capture candidate order, selected evidence, answers and citations, rerank latency, CPU private peak, minimum free commit, and explicit degraded/refused states. Stop on admission refusal or evidence regression. `MAINTIDOC_RERANK_BATCH_SIZE` already validates 2/4/8; no code or default change is justified by current traces.

## Local verification

CPU-only: `PYTHONPATH=src;.;scripts/phase1 .venv/Scripts/python -m pytest tests/test_assistant_runtime.py tests/test_p7_s2_latency_quality.py tests/test_r1b_stabilization.py -q` → **77 passed**. No model-backed run performed for this report.

# P6-S4 — Reactive RAG delivery candidate

Owner requirement (2026-12-14, DERIVED/local): a complete, verified warm answer in strictly less than 10 seconds, with immediate conversational feedback. The owner has not accepted P6-S4 or Phase 6. Baseline: 72d712ec007d9f015960709c2c74f6794fc7ff33, V4 local targeted live gate and 664 reference tests. Those results apply only to that revision.

## LEARN

CHG-0277 already documents that zero reranking lost the correct Series 3000 passage (clarification; page 23 absent), and CHG-0276 shows that depth 5 alone did not improve the worst-case latency sufficiently. Do not simply disable the original reranker. In the archived warm Searchline 1024-token trace (04-text-searchline-1024), wall time was about 31.66 s; exclusive spans attributed about 12.27 s to worker replies, 8.83 s to request.integrity* and 5.30 s to Ollama requests. These measurements are historical, not new benchmarks.

## BUILD — candidate

- Reuse prewarm_local to authorize the ready corpus and check compatible model manifests, warm CPU query/reranking and Qwen under existing locks. Reactive Streamlit form is disabled on failed startup; import remains available. Existing native idle expiry and request admission checks remain. Startup is cached, not a claim of perpetual residency.
- Immediately display the submitted user question and existing stage progress. Render authorized page images only when requested. Reuse source bytes from the final mandatory session guard for immediate text documentary display, without caching them between requests or changing existing session-store checks. Other UI paths keep their original behavior.
- Keep the original ranking as the default in the application. Isolated pilot adds depth 3 and an experimental zero-depth channel-preserving shortlist (retains bilingual/focused candidates). Neither is automatically promoted.
- Isolated adaptive route: fast only when a narrowly factual question identifies a unique title scope, the global head belongs to that scope and dense plus independent lexical heads agree uniquely. Otherwise use the original depth. These are deliberately conservative proposed ranking criteria, not calibrated probabilities or proof of support. Existing catalogue, photo, listing, authorization, generation, review, refusal and citation paths are preserved.
- Streaming raw Qwen JSON to the browser is intentionally not implemented in this increment. The UI streams progress, then displays only verified content. Remaining: benchmark, refine retrieval/integrity overhead and routing from evidence, safe verified output streaming, end-to-end UI qualification.

## TEST — Windows workstation only

Stop any active Streamlit/inference process using these workers before the isolated trial. Docker Desktop, existing local stores, approved models and frozen fixtures must be available; do not download, reindex or reset them.

From the repository root:

```powershell
.\scripts\phase6\Start-P6S4Reactive.ps1 -Benchmark
```

Runs focused unit tests in the original runtime; then an optimized live prime (not counted as warm), followed by interleaved reference, zero-shortlist, depth-3 and adaptive trials on Searchline voltage and Series 3000 icon. Optional `-Mode depth-5` for comparison. Evidence in a unique scratch/p6-s4-recovery/reactive-* folder, one exclusive JSON record per trial. A nonzero exit when the latency target is not met is intentional; no rollback of the baseline or promotion of any route.

Only after screening, use `-Benchmark -Expanded -Repetitions 2 -Mode reference,adaptive` (or the winning candidate) to test frozen text controls and safe non-answers. Perform manual semantic citation review, the project reference suite (scripts/phase6/reference-regression-tests.txt, original runtime), new focused tests, and the isolated S4 integration contracts with their own runner. Test visual and maintenance paths separately; never infer coverage from text-only tests.

For the interactive UI (original ranking remains active):

```powershell
.\scripts\phase6\Start-P6S4Reactive.ps1
```

The user must measure submission-to-verified-render time, not only the isolated backend. Cold startup is recorded separately. No unverified maintenance instructions may be published while generating.

## REVIEW — gate

No candidate is approved merely because one test is faster. Require unchanged expected decisions, fact anchors, source page and exact citation verification; safe abstentions and ACL/MCP safeguards; strict <10 s complete warm response; responsive UI; regression and integration evidence; explicit owner acceptance. No model weights, document sources, indexes, network/security policy or historical evidence changed. P6-S4 stays open. Phase 7 needs separate scope and authorization.

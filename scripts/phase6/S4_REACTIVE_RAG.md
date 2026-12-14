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


## CHG-0289 — screening review and scoped read optimization

Owner-provided local evidence: `scratch/p6-s4-recovery/reactive-20261214T220340574823Z`. Previous revision bf42b81: 72 focused tests passed. Reference warm 35.104/38.669 s, zero-shortlist 16.882/23.627 s (Series clarified), depth-3 20.052/32.334 s (Series clarified), adaptive 38.730/36.768 s (both deep). No route met <10 s. Prime 298.228 s is not a warm sample. The zero-shortlist Searchline answer spent 7.347 s in Ollama requests and 10.253 s in the seven exclusive integrity_* / integrity operations; 16.280 s outside Ollama. Reranking is not the only blocker.

Candidate changes: use the existing narrow profile projection during corpus admission instead of the full report, still verify the current local PDF, MinIO PDF and live index authority; deep-copy the authority snapshot and check again at the end of admission. IndexDatabase.authorized uses existing read_connection when available so the previously defined READ COMMITTED verification scopes actually cover index queries as well. Candidate search uses a read transaction per index, not across model inference. Reactive local UI no longer starts Compose/schema initialization on each turn; startup still does so, and later failures remain explicit. Added tests for profile/PDF admission, revision changes and fresh SQL with connection reuse. No PDF integrity cache, authorization-result cache, or skipped citation/model review. No ranking promotion.

The earlier 72-pass result does not validate these changes. Run focused original-runtime tests (including test_retrieval.py and test_request_service_bindings.py) before live evaluation. The improvement magnitude is unknown; no <10 s claim. Remaining major work: ranking recall for explicit manual scope and safe latency optimization of repeated source/record verification; verified streaming and final acceptance remain open. Do not repeat already rejected zero-shortlist/depth-3 campaigns solely to reproduce the same outcome.


## CHG-0290 — local CHG-0289 review and named-manual ranking candidate

Owner-provided evidence: `scratch/p6-s4-recovery/reactive-20261214T222249081938Z` at 391f9a1. Focused suites: 142 PASS; benchmark launcher subset: 75 PASS (not additive). Series 3000 warm 29.560 s vs 35.104 s; Searchline 27.280 s vs 38.669 s. Median 28.420 s vs 36.886 s (22.95% reduction); both expected answer quality checks pass. These are two warm samples, not general p95, and timing improvement cannot be assigned entirely to one operation without new detailed spans. Cold prime 290.821 s; <10 s still fails. Stash comparison for six paths is empty; stash retained.

Reinspection of the owner diagnostic archive `MAINTiDOC-Diagnostic-20261214-210114.zip` (historical before CHG-0289): in successful Series trace 05-control-series-icon-1024, p23-paragraph-458 was bilingual rank 1 within its index, corpus rank 62, rerank input rank 11, output rank 1. In successful Searchline trace 04-text-searchline-1024, cited p24-paragraph-451 and p63-paragraph-1361 were hybrid ranks 1 and 2 in their index, corpus ranks 3 and 8. This supports testing a named-manual channel shortlist rather than reducing global depth blindly. No fixture identifiers, pages or expected facts are used in application routing.

Candidate `scoped-zero`: for a factual request matching a unique authorized manual title, reserve up to three distinct focused/bilingual/hybrid/dense channel leaders, retain the complete global ranking tail, and bypass cross-encoder only in this experimental mode. Comparisons, alternatives, unsupported/ambiguous title matches and inconsistent channels use original ranking. A conjunction alone is not necessarily a multi-manual comparison. Preserve chosen passages against incidental neighbor displacement. This is an uncalibrated ranking hypothesis, not evidence of semantic support; it keeps independent Qwen review, live authorization, exact citations and all other safeguards. Normal application ranking remains unchanged. New tests are pending.

Next screening (one prime and two warm requests only): `.\\scripts\\phase6\\Start-P6S4Reactive.ps1 -Benchmark -Mode scoped-zero`. Default benchmark now screens this candidate; older modes remain explicitly selectable. Never promote on the basis of these two cases. Keep the original CHG-0289 ranking if quality fails. Further source integrity and generation optimization and verified streaming remain necessary. No human closure or general performance guarantee.


## CHG-0291 — scoped-zero screening review and conditional/compact candidate

Owner-provided evidence at 84930d3: `scratch/p6-s4-recovery/reactive-20261214T223324093137Z`. 77 focused tests PASS. Searchline: fast, depth 0, correct answer, 13.319 s vs 27.280 s reference at 391f9a1. Series: deep, depth 20, correct answer, 25.928 s. The reason `non_factual_or_complex` is explained by the scoped router treating the disjunction in a negated condition as an alternative. Neither warm case passed <10 s; median 19.623 s. Cold prime 140.710 s, not included. No general quality or latency qualification.

Correct the router to recognize the bounded syntactic pattern `no/aucun/aucune + word + or/ou + word`, without waiving the unique-manual or other complexity checks. Multiple named manuals and additional alternatives continue to fall back. Add optional concise generation on the isolated text documentary fast route only: retain all requested facts, necessary conditions, units and supporting exact quotes, reduce repetition and quote length where possible. Original schema, token limit, prompt rules, independent critic, source checks and refusal behavior unchanged; no raw generation streamed. Normal application ranking and generation unchanged. New tests cover the routing distinction and compact prompt contract. New mode `scoped-compact` is the benchmark default, and prints generation/review/rerank durations, generated tokens and exclusive timing spans directly; older modes remain available. One prime and two warm cases are sufficient for the next screening, not for final acceptance.

Run `.\\scripts\\phase6\\Start-P6S4Reactive.ps1 -Benchmark -Mode scoped-compact`. New local regression and live evidence pending. Further reduction below 10 s is not established, verified streaming remains unfinished, and P6-S4 is not closed.


## CHG-0292 — scoped-compact evidence and concurrent source-read candidate

Owner evidence at b3221dc: `scratch/p6-s4-recovery/reactive-20261214T224145210351Z`, 82 focused tests PASS. Both warm questions use fast scoped routing with zero reranking and pass the two-case answer checks: Series 14.094 s, Searchline 13.743 s; median 13.919 s, max 14.094 s. Ollama exclusive wall time 5.833/6.101 s; remaining wall time 8.261/7.642 s. Exclusive PDF integrity reads 2.428/2.327 s. No proof that concise prompting independently improved latency; Searchline was 13.319 s in CHG-0290. Cold prime excluded. Strict <10 s still FAIL.

Candidate `scoped-parallel`: overlap independent source admission reads, per-index retrieval and per-source reauthorization within each existing verification gate, at most four request-local threads. Each task inherits its own copied context, retains current authorization, source/profile/record checks and the existing read-only verification transaction. Preserve source order and all candidates, wait for all tasks before leaving each gate, propagate failures and never return partial verification. No model inference is parallelized, no authority/source cache added, no verification or critic removed. Normal application defaults remain serial; only the isolated text benchmark sets the flag. Per-index summed timing measures cumulative work, not elapsed corpus wall time; concurrent spans can overlap. Three new tests cover context/failure, uncited-source integrity/revocation, and retrieval before ranking. New regression and real execution pending.

Run `.\\scripts\\phase6\\Start-P6S4Reactive.ps1 -Benchmark -Mode scoped-parallel`. Benchmark now primes the selected mode rather than spending time on the unrelated reference reranker. Compare against CHG-0291, not a new reference run. No guarantee concurrency reaches <10 s, and no promotion based on two cases. Final interactive streaming, representative/security regressions and human acceptance remain open.


## CHG-0293 — CHG-0292 screening and qualification protocol

Owner evidence at 208c7d6: `scratch/p6-s4-recovery/reactive-20261214T225046373669Z`. 85 focused tests PASS. Two correct cited warm answers, depth 0 and reused workers: Series 9.760 s (target PASS), Searchline 10.969 s (target FAIL), median 10.364 s. Relative to CHG-0291 median 13.919 s, improvement 25.5%; relative to original 36.886 s, 71.9%. Cold prime 80.121 s, excluded. Searchline Ollama 6.242 s and remaining 4.727 s; Series Ollama 5.042 s and remaining 4.718 s. Concurrent spans must not be attributed solely to PDF reads. Two samples are insufficient for p95 or general latency qualification.

Keep the inference pipeline unchanged for the next run. Add explicit `-Qualification` switch (disabled by default) to omit the diagnostic resource sampler, which invokes nvidia-smi every second, and all-candidate passage tracing. Keep timing spans, actual answer evaluation, live authorization, verification, citations, model calls and strict <10 s wall-clock gate. Timer boundary is the same as the previously profiled run (through governed execution completion, before sampler cleanup/evaluation). Record instrumentation settings, wall time and application time separately. No assumption that reduced instrumentation is sufficient to meet target; no retrospective change of failed benchmark. This is still an isolated local text qualification, not the browser rendering measurement.

Run `.\\scripts\\phase6\\Start-P6S4Reactive.ps1 -Benchmark -Qualification -Mode scoped-parallel -Repetitions 3` for six warm samples and one prime. Require all six correct and strictly under 10 s; report failures, not averages alone. Next broaden quality/security and measure interactive submit-to-verified-render latency; deep fallback may remain slower and must not be hidden. No ranking promotion, verified streaming delivery or human closure. New qualification option not yet locally executed.


## CHG-0294 — qualification failure: incomplete answer, linked-quotation candidate

Owner evidence at 04076d4: `scratch/p6-s4-recovery/reactive-20261214T225736426405Z`. 85 focused tests PASS. Six warm latencies 9.331, 11.430, 9.473, 11.071, 10.841, 10.819 s; median 10.830 s, max 11.430 s. Five of six quality PASS, two of six latency PASS, one of six combined PASS. Cold prime 45.240 s. Low-instrumentation protocol did not establish consistent improvement. All six requests used fast scoped routing with reused query workers. No general qualification.

Read-only comparison of owner evidence 002/005/006 establishes that the failed Series answer cited the correct passage p23-paragraph-458 and stated the frequency (French equivalent of every second) but omitted the identity of the icon. Successful answers from the same passage supplied both facts. This is answer completeness failure, not missing retrieval evidence; the frequency-anchor false negative does not make the incomplete response acceptable. The existing semantic critic can accept an individual supported claim while missing another requested fact. No reason to alter retrieval or weaken benchmark anchors.

New isolated `scoped-linked` mode extends scoped-parallel: instruct generator to cover all requested information, including identity plus value/frequency when applicable. Independent critic explicitly checks completeness for answer decisions and rejects incomplete answers via existing supported flags. For an already selected text source of length 12–450 characters, permit a short wire quote reference (@S1 etc.) bound to its own source_id. Resolve to the exact original text before canonical answer validation, review, persistence or publication. Longer evidence uses literal quotes; invalid links use the existing bounded literal-quote retry or fail closed. No model-generated quotation reconstruction, no fixture-specific facts, no security/authorization changes, no deletion of independent reviewer. Original prompts/schema contracts remain defaults; only wire quote minimum changes for eligible links. Report eligible and used link counts, completeness-review use and fact anchors. Two new mocked tests exercise original restoration, cross-source/unknown link refusal, literal and long-text handling and independent reviewer refusal. Mocked tests do not establish model completeness or speed.

Run `.\\scripts\\phase6\\Start-P6S4Reactive.ps1 -Benchmark -Qualification -Mode scoped-linked -Repetitions 3` once. Compare all six warm runs with CHG-0293. Require all six quality and latency PASS; never accept an incomplete answer just because its quote is correct. No promise that links save sufficient time or that the model obeys the new completeness instructions. Broader quality/security, interactive rendering/streaming and owner acceptance remain open.


## CHG-0295 — completeness screening passes; constrain citation serialization

Owner evidence at c245095: `scratch/p6-s4-recovery/reactive-20261214T231046122767Z`. 87 focused tests PASS. Six warm answers pass quality and expected-page checks; all six have both required fact anchors. Latencies 10.068, 10.662, 9.396, 10.672, 9.742, 10.593 s; median 10.330 s, max 10.672 s, combined gate 2/6. Cold prime 37.534 s. Strict <10 s qualification remains FAILED. All seven requests report five eligible quote links but zero used; optional links did not establish a speedup. Completeness improved on this small sample, not universally established.

Retain completeness instructions and independent review. When all selected evidence entries qualify as short exact text links, constrain the first generation wire quote field to the enumerated link IDs. Check the returned links server-side against the selected source_id and restore exact evidence text before existing answer validation, reviewer, receipt or publication. When not all entries qualify, retain the prior mixed/literal route. A malformed or nonconforming first response may use the existing bounded literal citation retry; record actual usage and whether the constrained route was activated. Do not count a fallback as evidence of link speedup. No changes to models, ranking, authorization, canonical answer schema, reviewer contract or acceptance threshold. One additional mocked test for literal retry and strengthened link tests; local tests and live inference pending.

Next run one two-question qualification screening: `.\\scripts\\phase6\\Start-P6S4Reactive.ps1 -Benchmark -Qualification -Mode scoped-linked -Repetitions 1`. Check both quality, actual links used and strict wall time before spending resources on a larger qualification. This is a new candidate at a new revision, not retrospective reclassification. Broader regression and interactive validation remain outstanding; P6-S4 is not closed.

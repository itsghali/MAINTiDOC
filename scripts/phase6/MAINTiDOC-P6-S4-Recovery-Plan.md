# MAINTiDOC — P6-S4 Final Recovery Plan

**Date:** 2026-12-14  
**Scope:** Resolve the two existing problems: incorrect/missing answers and excessive response latency.  
**Authority:** Follow the repository's AGENTS.md, approved project requirements and ENGINE (LEARN → BUILD → TEST → REVIEW). This plan replaces the previous *active recovery roadmap*, not historical evidence, accepted requirements or human approval gates. If an actual governance conflict exists, identify it and stop only the affected action.

## Starting point and execution rules

- Work on the current local branch; inspect branch, working tree and existing recovery artifacts before changing anything. Preserve all tracked/untracked work, datasets, indexes, models, weights, configuration, and historical evidence. Do not reset, clean, overwrite unrelated changes, commit, push, merge or close the sprint without authorization.
- Latest known applied correction: CHG-0265 / R05A (December 13). Its complete validation outcome is not confirmed in this handoff. Read actual local evidence, including any newer work, and mark tasks already satisfied by evidence as complete; do not redo them.
- Reuse the existing evaluation suites, traces, and runtime benchmarks. Infrastructure and asset coexistence previously passed isolated checks; do not restart infrastructure recovery unless new evidence warrants it. No new features, broad refactoring, model replacement, or wholesale reingestion. Make minimal targeted changes only when justified by an observed failure.
- Continue autonomously across tasks within approved scope. Use evidence-driven, incremental changes and focused regression tests. Do not stop after every report or successful intermediate test. Stop for a genuine blocker, a required human decision, a risk of data loss, or the final human acceptance gate. Do not bypass any existing mandatory gate.
- Maintain one current task/status table in the existing project tracking mechanism; preserve the historical roadmap. Do not create another parallel recovery process or duplicate existing diagnostics.

## Block A — Problem 1: incorrect or missing answers

### A1 — Recover the latest validation (LEARN)
Read CHG-0265/R05A logs, benchmark artifacts and any subsequent evidence. Identify the exact code/configuration tested, its outcome, and unresolved cases. If a required result does not exist or is stale, run only the missing relevant validation. Do not reapply the patch blindly.

### A2 — Establish remaining failures (TEST)
Use the existing real evaluation questions and expected passages, keeping held-out questions independent of tuning where available. In particular, preserve the previously successful text-series/S3KAL2 case (page 35), and test control-series-icon against p23-paragraph-458 (page 23). Reuse other established text, image/multimodal, ambiguous and unanswerable cases. For each failure, identify the first broken stage: extraction/index availability, retrieval channel, fusion/shortlist, reranking, context assembly, generation, or review/citation. Record actual ranks, selected context, and answer/decision where available. Do not diagnose already-passing stages again.

### A3 — Fix demonstrated causes (BUILD → TEST)
Make the smallest generalizable correction at the first failing stage, then rerun affected tests and relevant regressions. For the known fusion failure, check whether R05A already retains the relevant candidate into reranking; if it does, investigate the next failing stage instead. Do not hardcode answers, document IDs or benchmark questions. Preserve access controls, evidence provenance, grounding and abstention. Iterate only while real failures remain.

### A4 — Validate Problem 1 (REVIEW)
Run the existing quality acceptance suite on the actual pipeline and report accuracy, retrieval hit rates, citation correctness, answer/clarify/abstain behavior, multimodal coverage and errors. Document sample sizes, denominators and failures. Compare against approved criteria; proposed targets if none are approved are listed below. Require no regression in existing mandatory tests. Proceed to Block B when quality meets the approved technical gate; retain any mandatory human gate. Do not claim quality is fixed solely from unit tests or a single correct answer.

## Block B — Problem 2: excessive latency

### B1 — Establish a comparable baseline (LEARN → TEST)
Benchmark the quality-validated pipeline under the same hardware, corpus, configuration, questions and output settings. Separate cold startup, first request, and successive warm requests; distinguish application latency from diagnostic harness overhead. Record per-stage timings and total end-to-end time. Earlier ~54.89 s warm measurements are historical, not the current baseline.

### B2 — Remove redundant verification overhead (BUILD → TEST)
Profile integrity and service-binding checks. Eliminate repeated invariant work where safe, with appropriate cache invalidation and failure handling. Never cache away required per-request authorization, revocation, tenant isolation, integrity guarantees or security checks. Reuse connections and validated immutable metadata where justified. Compare matched timings and run security regressions.

### B3 — Optimize reranking (BUILD → TEST)
Use measured evidence to tune candidate counts, batching and conditional reranking only if needed. Do not sacrifice relevant-candidate coverage, ranking quality or multimodal grounding. Compare with A4 on the same suite, including the original fusion failure.

### B4 — Verify model lifecycle (TEST → BUILD if necessary)
Confirm BGE-M3, CLIP (when needed), reranker and Qwen are reused appropriately across requests, using the existing persistent-worker design. Ensure no redundant PDF extraction, chunk embedding, index rebuild, or model reload per question. Measure cold and warm behavior and check CPU/GPU coexistence, VRAM pressure, timeout handling and idle/restart behavior. Change the lifecycle only if evidence shows a problem; do not assume every model can fit on the GPU simultaneously.

### B5 — Validate Problem 2 (REVIEW)
Run representative repeated requests using actual application entry points. Report cold startup separately from warm end-to-end latency, sample counts, median, p95 (where sample size is sufficient), maximum, errors and stage timings. Use identical conditions for before/after comparisons. Verify no quality degradation against A4. If a proposed performance target cannot be met on the current hardware, report measured constraints and remaining options without silently relaxing criteria or declaring success.

## Block C — Final acceptance

### C1 — Full regression
Run the approved full functional, integration, security and regression suites. Report exact pass/fail/skip counts, exit status, logs and any unresolved failures. Confirm preservation of data, model weights and existing project constraints.

### C2 — Real application acceptance
Exercise the actual user-facing application, not only isolated scripts. Test successive text questions, supported multimodal questions, citations, unavailable evidence, permissions and error handling. Show end-to-end quality and latency evidence under the final configuration. If a live UI cannot be tested, explicitly identify that limitation; do not substitute mock success.

### C3 — Human acceptance and closure
Produce one concise review: baseline vs final metrics, remaining failures, files changed, test evidence paths, task statuses and limitations. Mark the sprint Awaiting Validation only when the technical gate passes. Request explicit human acceptance before marking Done or closing P6-S4; no automatic merge/push/closure.

## Acceptance criteria

Existing approved requirements take precedence. The following are **proposed engineering targets**, not newly approved requirements or measured results:

| Metric | Proposed target |
|---|---|
| Answer correctness | ≥90% |
| Retrieval Hit@5 | ≥90% |
| Retrieval Hit@20 | ≥95% |
| Warm textual end-to-end latency | <10 seconds; report median, p95 and individual results |
| Warm multimodal end-to-end latency | <15 seconds; report distribution |
| Cold startup | <90 seconds, measured separately |
| Unsupported/incorrect citations | 0 in acceptance suite |
| Runtime errors and security regressions | 0 in mandatory acceptance suite |
| Full mandatory regression suite | PASS |

Use approved definitions and thresholds where present. Do not invent metrics, silently change the suite, exclude failures, or present proposed targets as achieved. If criteria need human approval, complete the available technical work and surface the decision at the relevant gate.

## Immediate next action

Start A1 now. Inspect actual local state and evidence, then execute A2–A4, B1–B5 and C1–C3 in order, skipping work only when valid existing evidence satisfies it. Fix only the two stated problems. End with the final acceptance report or a documented genuine blocker.

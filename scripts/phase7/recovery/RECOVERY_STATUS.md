# MAINTiDOC — Recovery Status (P7-S2)

**Current stage** — R2 pipeline parity accepted under CHG-0371, 2026-12-21. Earlier accelerated R2–R8 work is retained below.\
**Status** — **R2 ACCEPTED WITH DOCUMENTED LIMITATIONS**. P7-S2 remains open. R3 awaits a separate start decision.\
**Sprint branch** — `feat/p7-s2-latency-quality` (`1b0693e`).\
**R2 working checkout** — descendant `claude/practical-brahmagupta-epqyft` (`09bf9d9`), with existing local changes.\
**Evidence** — [R2 pipeline parity report](R2_PIPELINE_PARITY.md).

## Offline follow-up to CHG-0355 (2026-12-20)

**NOT QUALIFIED.** Re-evaluation of the unchanged five-turn capture is in
`data/phase7/s2/recovery/r2r8-offline-review-20261220/`. The answer-bound
external AI review checked all four displayed claims against the exact
Searchline PDF (SHA-256 prefix `33a6a299`). It is separate from the answering
model and does not constitute human acceptance. Both voltage answers pass
(p.24). The p.63 message timing is supported, but the final answer omits the
alignment criterion. The original reviewer returned [true, false, false],
rejecting the alignment explanation and a further claim. Two SAN questions
abstained. Strict pass rate 2/5. All four displayed claims have supporting
citations, a very small sample that excludes both abstentions.

The evaluator now separates a nominally warm submission observed during
startup. The same capture yields startup 307.93 s (271.09 s readiness),
four warm observations p50 34.695 s, p95 42.473 s, maximum 43.43 s.
The RAID turn had 128 fused candidates and 10 reranker inputs (17.975 s).
The alarm turn had 130 candidates and 20 reranker inputs (25.308 s).
Both searched four indexes. Neither generation input contains the required
rows. The historical traces cannot locate the first stage at which they
went missing. The active PostgreSQL pointer is still unverified.

The isolated qualification runner enables local passage-rank diagnostics
in `quality-r1b.jsonl` (stage `retrieval_ranks`). Match a question by its
UTF-8 SHA-256, then join `passage_ref` across channels, fusion, reranker
input/output, selection and packing. Use the source hash, page and text
digest to check the exact row. Inspect dropped counts before inferring
absence. The new rank entries contain no passage or question text. Existing
generation/review entries contain TEST_ONLY data and must stay private.

The opt-in `MAINTIDOC_RECOVERY_SCOPED_ROWS=1` experiment for text questions
reserves up to three slots for attribute rows from one explicitly named
model's authorized manual, retaining global leaders and the full tail.
It limits this matched route to at most five reranker inputs. The ordinary
route has no such cap. Unscored candidates no longer inherit a score via
duplicate text. No verifier bypass, model change or index write.
In a controlled four-index simulation with deliberately buried rows, the
archived p.2 table and three p.5 rows from the matching SAN PDF reached
reranker input (1/1 and 3/3 versus 0/1 and 0/3). A neutral scorer was used.
This establishes shortlist behavior only. No live improvement is claimed.

Verification: 664 passed, one local Ollama store check skipped, one Qdrant
compatibility warning across 41 selected Python test files. Frontend build
passed. The initial default temporary directory caused a SQLite fixture
failure, resolved with a fresh repo-local pytest base directory. Collection
with the default model directory was denied, so the offline run used an
empty model path. Docker and D:\models were inaccessible in this session.

Next, on the authorized host, run the same isolated five-case manifest with
the experiment off, then on, in separate processes and fresh run directories.
Compare row ranks and exact answers, source/profile parity, reranker time,
readiness and total latency. If missing from every channel, inspect active
generation and query recall before further reranker tuning. If present in
the input but lost afterward, examine neural scores, page limits and packing.
Recheck the separate p.63 critic failure. The full suite, direct replay,
held-out, cross-document and photo qualification and owner decision stay open.

## R2-R8 team continuation (2026-12-20)

- Six native Codex subagents examined R2/R4 runtime, R3 web, R5 ingestion, R6 retrieval, R7 grounding and R8 evaluation. Exclusive file ownership and a dirty-file hash baseline were recorded in `data/phase7/s2/recovery/r2-r8-team-20261220T145748Z/coordination-baseline.json`. No competing recovery CLI was observed. Existing dirty work was preserved.
- R2/R4: `r2_runtime_attribution.md` shows historical P6 direct replay is not a web parity baseline. Six R1-B live rerank calls used 10–15 candidates and took 7.22–12.72 s; inference dominated. No model or batch default changed.
- R3: Keycloak reuses the HTTP transport but performs fresh introspection/revalidation. The web UI can render a newly authorized settled answer before its full conversation reread; a later 403 clears it. No auth, ACL, quota or CSP relaxation.
- R5: read-only Qdrant check on the current UI-local index found SAN RAID evidence on p.2 and alarm rows on p.5 with matching source/page/vector metadata. PostgreSQL ACTIVE pointer was not separately verified. No ingestion or active-index change.
- R6: bounded identity-fragment prioritization now precedes `choose_text` in candidate mode; no candidate or source discarded. Saved R1-B artifacts lack candidate rankings, so whether answer-bearing rows entered the candidate pool remains unproven.
- R7: reviewer instructions now compare accent/OCR/table formatting while preserving value, unit, condition, negation and source checks. Critic refusal remains; no unverified single-claim retry. R8 added a frozen-source manifest and fail-closed, answer-digest-bound review reporter.
- Focused security/functional suite after integration: **273 passed, 1 Qdrant compatibility warning**. Frontend production build passed. `git diff --check` had no whitespace errors.
- Lead-run authenticated five-case smoke: `data/phase7/s2/recovery/r2r8-postchange-smoke-20261220T181900Z/`. Five turns captured; 5/5 trace coverage, stable runtime identity, verified reopen, zero resource/encoding/consistency failures, minimum free commit **7,429.9 MiB**. Cold first turn **307.93 s** (271.09 s readiness wait); subsequent four turns **p50 34.70 s, p95 42.47 s, max 43.43 s**. Manifest labels the first turn warm; the reporter's five-turn warm p50 37.05 s/p95 255.03 s must not be interpreted as a true warm population.
- Strict correctness: **3 FAIL** (one missing required fact, two unexpected abstentions on RAID/orange); **2 PENDING_INDEPENDENT_REVIEW**. R8 verdict **NOT_QUALIFIED**. No post-change 12-case run, parity direct replay, bound independent claim review, holdout/fresh/multimodal qualification, or complete final regression has been performed. The approximately 10 s warm target and 90% answer/citation targets are not met or qualified.
- P7-S2 remains open for technical recovery and final owner decision. No ticket approval, sprint closure, P7-S3, commit, push or merge.

## Track Status

| Stage | Goal | Status |
| --- | --- | --- |
| R1 | Runtime identity stabilization, instrumentation, strict evaluation protocol, baseline | **ACCEPTED WITH LIMITATIONS** (owner, 2026-12-20) |
| R1-B | Measured memory admission, coordinated startup/request admission, strengthened evaluation, complete live baseline | **ACCEPTED WITH DOCUMENTED LIMITATIONS** (owner, 2026-12-20) |
| R2–R8 | Latency optimization, quality tuning, auth optimization, full qualification | AUTHORIZED; qualification-policy setup verified; remaining work in progress |

## Accelerated execution evidence

- Isolated qualification runner creates `private/qualification-policy.json` per run via `MAINTIDOC_GOVERNANCE_POLICY`: window 3600 s, requests 240, models 1920, GPU 480, photos 120. All other parameters retain `Policy()` defaults. Run-local web session DB and a SQLite backup of the fictional MCP DB prevent reuse of the source runtime's quota history. No quota DB deletion or usage reset.
- `runtime-config-public.json` records the effective policy path and all non-secret runtime settings. Policy file records every effective policy value. These are TEST_ONLY run artifacts; the normal launcher without this policy retains `Policy()` defaults.
- `PYTHONPATH=src;.;scripts/phase1 .venv/Scripts/python -m pytest tests/test_r1b_stabilization.py tests/test_recovery_qualification_policy.py -q`: **39 passed**. A separate fixture exhausted the normal 12-request limit and verified `USER_QUOTA_EXCEEDED`.
- The five-turn smoke above supersedes the earlier preflight status. Full R8 qualification remains open. R1-B results below are historical.
- First 5-case authenticated smoke `r2-qualification-smoke-20261220` reached OIDC login and prewarm, then the reranker reported `RESOURCE_LIMIT` (`commit_admission`). Preflight: 9,774.8 MiB free commit, staged residency; after CPU query/Qwen: about 3,535 MiB free. Run stopped without a latency/quality verdict; logs and memory snapshots retained. A pre-existing Ollama `llama-server.exe` held 8.42 GiB private commit. Do not attribute the failed run to quota policy or declare application regression from this insufficient-memory setup.

## Key Artifacts

R1-B:

- [R1B_STABILIZATION.md](R1B_STABILIZATION.md)
- [Run-R1BValidation.ps1](Run-R1BValidation.ps1), [r1b_live_support.py](r1b_live_support.py), [r1b_memory_probe.py](r1b_memory_probe.py), [r1b_summarize.py](r1b_summarize.py)
- [memory_admission.py](../../../src/maintidoc/assistant/memory_admission.py), [readiness.py](../../../src/maintidoc/security/readiness.py)
- [r1b-representative-cases-v2.json](../../../data/phase7/s2/recovery/manifests/r1b-representative-cases-v2.json), [r1b-live-cases-v1.json](../../../data/phase7/s2/recovery/manifests/r1b-live-cases-v1.json)
- [test_r1b_stabilization.py](../../../tests/test_r1b_stabilization.py)
- Evidence: `data/phase7/s2/recovery/r1b-*` (main runs `r1b-live-20261220T121545Z`, `r1b-live2-20261220T130020Z`; probes `r1b-20261220T114729Z/memory`; low-memory `r1b-lowmem-*`; unavailable `r1b-unavail-20261220T124139Z`)
- Outcome: 24/24 live turns technically complete, 0 `RESOURCE_LIMIT` / `ENCODING_FAILED` / `CONSISTENCY_FAILED`, min free commit 4.54 GiB, reload 12/12 ×2, runtime stable. Quality: 5 `UNEXPECTED_ABSTENTION` per run (RAID, orange light) recorded for R2+; warm p50 26.8–33.8 s.

R1:

- [R1_BASELINE.md](R1_BASELINE.md)
- [eval_protocol.py](eval_protocol.py)
- [Run-R1Baseline.ps1](Run-R1Baseline.ps1)
- [r1-baseline-manifest-v1.json](../../../data/phase7/s2/recovery/manifests/r1-baseline-manifest-v1.json)
- [r1-representative-cases-v1.json](../../../data/phase7/s2/recovery/manifests/r1-representative-cases-v1.json)
- [r1-recovery-live.spec.ts](../../../frontend/e2e/r1-recovery-live.spec.ts)
- [observability_analysis.py](../../../src/maintidoc/observability_analysis.py)
- [test_r1_recovery.py](../../../tests/test_r1_recovery.py)
- Live baseline evidence: `data/phase7/s2/recovery/r1-baseline-live-20261220T112900Z/`
- Historical re-analysis: `data/phase7/s2/recovery/r1-historical-reanalysis-20261220/`

## Governance & Safety

- `runtime_stamp` validation is preserved (incompatible revisions are never accepted blindly).
- Holdout set `qualification-holdout-v1` remains isolated (`tune_allowed: false`).
- Smoke test verdicts (`SMOKE_ONLY_PASS`) never qualify functional correctness.
- Semantic citation support requires independent review (`PENDING_INDEPENDENT_REVIEW` otherwise).
- CSP and security headers remain unchanged; `/api/v1/health` JSON contract unchanged.

## R2 shared profile checkpoint (2026-12-20)

Implementation and targeted tests are recorded by CHG-0357 and R2_CONFIGURATION.md. The first isolated authenticated ranking arm started in data/phase7/s2/recovery/r2-web-interactive-20261220T190202Z; generic-comparison follows only if the first produces an evaluation. R2 is in Testing. Live direct/Web equivalence still requires a matching authorized corpus, index generation and identity; independent semantic review remains separate.

## R2 authenticated Web result (2026-12-20)

See CHG-0358 and r2-web-comparison-20261220.json. Web/Web trial completed; both profile arms failed strict correctness (3 fail, 2 pending independent review). Generic has lower observed warm latency, still above target, and was not promoted. Matching authorized direct/Web fixture and independent semantic review remain open. No qualification or closure.

## R2 same-corpus live verification (2026-12-20)

CHG-0359 records 5/5 direct HTTP/Web parity for observed decisions, visible evidence pages, citation references and model-call budgets using one authorized corpus and stable runtime. RAID and orange alarm still fail the expected behavior. Native Python fixture equivalence, semantic qualification and broader coverage are open; R2 is not qualified.

## R2 retrieval fix — step 1: rank baseline tooling (2026-12-20, CHG-0360)

**Goal of the R2 retrieval fix:** gold page in the prompt for 5/5 paired questions, no clarification on RAID or the orange alarm, API and Web still matching. Latency is out of scope; R3 is not started.

**What the code shows.** In the `interactive` profile, both merges already use reciprocal rank fusion with k=60: per manual (`retrieval.py`, `text_mode='candidate'`) and across manuals (`corpus.rank_candidate_corpus` → `weighted_rrf`). With four equal-weight manuals, the cross-manual merge is roughly an interleave. A merged rank of #28 therefore means about rank 7 inside the gold manual, and #11 about rank 3. Replacing the merge with RRF would change nothing. A per-manual quota of 5 would cut the orange page; a quota of 8 fills 32 slots, more than the 20-slot window. Agreed with the owner: measure first, then dedupe by page; the quota is only a fallback. The rerank window is 20 when a bilingual channel exists, else 10. Shortlist and rerank helpers reject windows above 20.

**Changed (no ranking behavior change):**
- `corpus._capture_recovery_ranks` also records a `ranking` summary in each `retrieval_ranks` entry: candidate count, rerank depth, route, fallback and numeric reranker timings. No text or identifiers. The trace already carried `source_sha256` and `page` per hit, so gold pages can be matched exactly.
- New `scripts/phase7/recovery/r2_rank_report.py`: for each case, reports the gold page's best rank inside its own manual (plus chunks and distinct pages ranked above it), after the merge, after the shortlist, rerank depth, rerank input/output rank, whether it was selected and whether it reached the prompt (`context.packed`), plus reranker seconds. Questions are matched by SHA-256; the report contains no question or passage text.
- New `tests/test_r2_rank_report.py` (5 tests), including an end-to-end pass through the real trace wrapper and a no-text-leak check.

**Tests (cloud container, offline):** `test_r2_rank_report`, `test_recovery_rank_path`, `test_corpus`, `test_reactive_rag`, `test_generic_ranking`: **73 passed**.

**Errors and fixes.** `test_recovery_rank_path::test_experiment_scores_deep_row_preserving_tail_and_global_leaders` failed on the pushed branch before any change. Cause: importing the worker module validates the default model root `D:/models`, which is not absolute on Linux (`Model root must be an absolute path`), and the ranking code reports this as `CONSISTENCY_FAILED`. This is a test-environment issue, not a ranking bug. It passes with `MAINTIDOC_MODEL_ROOT` set to an absolute local path. Missing container packages were installed in a throwaway venv (the pinned `langgraph==1.2.20`, `langchain-core==1.7.6` and `langgraph-checkpoint-sqlite==3.1.3`, plus the other imports the tests need). No project dependency was changed.

**Live baseline: not run yet.** The cloud session cannot reach the host: the MAINTiDOC folder is not in the Remote Control list. The CHG-0359 run used the R1-B launcher, which already sets `MAINTIDOC_RECOVERY_RANK_TRACE=1`. Its `quality-r1b.jsonl` should therefore already contain the baseline ranks. Those older entries lack the new `ranking` summary (depth and reranker time appear as `—`). The gold-page manifest for the 5 questions (source SHA-256 and pages checked against the PDFs) still needs to be written on the host.

### Step 1 result: baseline from the CHG-0359 trace (owner run on the host, 2026-12-20)

Offline report on `r2-authenticated-parity-20261220T191801Z` with no server or model run. The cases file was identified by its SHA-256 in `same-corpus-parity.json` (`run-meta.json` was absent). All 5 questions matched both traces; all 4 PDF hashes matched the run. The gold manifest and `r2-rank-baseline.json` are saved on the host only.

| case | own-manual rank (distinct pages ahead) | merged rank (distinct pages ahead) | rerank window | reached reranker | in prompt |
|---|---|---|---|---|---|
| voltage | 1 (0) | 3 (2) | — | yes, #3 → #1 | yes |
| voltage-range | 1 (0) | 3 (2) | — | yes, #3 → #1 | yes |
| install-failed | 1 (0) | 4 (3) | — | yes, #4 → #1 | yes |
| raid | 3 (2) | 11 (10) | 10 | no | no |
| orange | 7 (3) | 28 (21) | 20 | no | no |

Both occurrences per case were identical. Gold page in prompt: 3/5 questions. This trace predates the ranking summary, so window size comes from RECOVERY_STATUS (130 and 128 candidates; 20 and 10 reranker inputs). Rerank time is not available.

Reading:
- **Orange:** 6 chunks from only 3 pages sit ahead of the gold page in its own manual. Per-manual page dedupe would make it rank 4 there, inside the 20 window → step 2.
- **RAID:** no duplicate page ahead, neither in its manual nor after the merge. Dedupe cannot help. It misses by one place because it gets the 10 window (no bilingual channel). A window of 20 would cover #11; 40 is not needed → step 4.

## R2 retrieval fix — step 2: per-manual page dedupe (2026-12-20, CHG-0361)

**Changed (opt-in, off by default):**
- `candidate_ranking.page_first_order`: within one manual's list, the first chunk of each page keeps its order and later chunks of the same page move behind all first chunks. Nothing is dropped; same-page chunks stay available for context fill.
- `corpus.rank_candidate_corpus(page_dedupe=…)`: applied to each manual's list before the k=60 cross-manual merge when `MAINTIDOC_R2_PAGE_DEDUPE=1`; records `r2_page_dedupe` in execution and the rank trace summary.
- `documentary_profile`: `MAINTIDOC_R2_PAGE_DEDUPE` is validated (0/1) and included in the profile fingerprint only when set. The Web and API runs therefore prove they use the same setting, and the default fingerprint, with existing sessions, is unchanged.
- `r2_rank_report.py --simulate`: replays the merge from the traced per-manual lists, without and with dedupe. The real merge breaks score ties by point ID, which the trace doesn't hold, so the simulator gives a best–worst range within the tie group. The no-dedupe range must contain the real merged rank. The channel shortlist is not modeled.
- New `tests/test_r2_page_dedupe.py` (5 tests): reorder drops nothing; a gold page at own rank 7 enters the 20 window only with dedupe; flag off = default output; profile fingerprint; simulator range contains the real merged rank.

**Tests (cloud container):** 85 passed across `test_r2_page_dedupe`, `test_r2_rank_report`, `test_recovery_rank_path`, `test_corpus`, `test_reactive_rag`, `test_generic_ranking` and 7 of 11 in `test_r2_documentary_profile`.

**Errors and fixes.**
- The first simulator returned exact ranks (27 vs real 25): with 4 equal-weight manuals every rank is a 4-way tie broken by point ID, so the simulator now reports a range.
- The new profile test raised `Model root must be an absolute path` on Linux; it now uses an absolute temp folder.
- Four tests in `test_r2_documentary_profile.py` fail the same way on the pushed branch without these changes (Linux only, Windows default `D:/models`); expected to pass on the host.

**Next (host):** run `--simulate` on the CHG-0359 trace to predict orange. Then, still before any live run, decide step 4 for RAID (10 → 20 window when there is no bilingual channel).

### R2 steps 3–4 (CHG-0362)

**Step 3:** no separate global page dedupe. Treat the absence of duplicate pages in the live shortlist as a hypothesis; check it from `rerank.input`. Page-first ordering is not a global uniqueness guarantee.

**Step 4:** `MAINTIDOC_R2_RERANK_DEPTH=20` expands the 10-slot branch, while the existing 20-slot branch remains 20. `40` is supported but is not the first live candidate. Unset it to revert without changing the default profile fingerprint. The neutral-score RAID fixture ranks the gold page #11; it is outside the default 10 inputs and inside the first 20. Unit evidence does not prove it survives context packing or gets cited. Run the same five authenticated API/Web pairs for Step 5; validate prompt entry, decision, citations and regressions separately from latency.

### R2 exact-passage follow-up (CHG-0363)

The Step 5 retry completed all five authenticated API/Web pairs on the same corpus; 8/10 turns contained a chunk from the expected page. The three controls' decisions, evidence references and budgets were unchanged. RAID cited page 4; page 2's #4 reranker hit was its equipment ID, not the RAID row/table. Orange's page 5 hit was its caption, not the alarm table. Its generation returned clarification without review. Exact PDF hashes matched both unselected tables.

The first candidate changes only the choice of representative within each page group. Opt in with `MAINTIDOC_R2_PAGE_EVIDENCE=1` plus existing per-manual dedupe and depth 20. Keep the same five questions for live comparison; compare answer passages, not just pages. Separate held-out positive/ambiguous cases and independent citation review are required for generalization; no context-packing or generation policy change is included here.

### R2 decision-policy experiment (CHG-0364)

The digest-matched isolated RAID probe reproduced clarification with full evidence and with the gold table alone. One explicit-absence prompt rule answered with the page 2 table, but generated a redundant page 4 claim whose quote omitted the qualifier; a missing serial number still clarified. The final opt-in candidate adds complete, non-redundant quotes and preserves clarification on true ambiguity. Rerank depth stays 20, page-evidence selection on for the experiment, no change to the built-in reviewer.

The live manifest combines the five previous exact questions and three frozen unseen cases, without changing either input; SHA-256 `4ee88212c34e80e060ddb0d7b1bd0b3994ad1e54e7bfaab6c4c9c0c03c22850b`. Treat live parity, exact supporting quotes, holdout quality, independent review and human acceptance separately. No hard-coded document IDs, alarm codes or page numbers in the runtime policy.


## CHG-0365 status: local verifier and companion tested, live gate blocked

- Prior run r2-generality-gate-20261220T213525Z: 5/8 on strict human-readable checks. Orange cases, two voltage controls, warranty excerpt answer and ambiguity abstention passed the original rubric. RAID had a valid page 2 answer plus truncated page 4 support for an extra claim. Installation Failed lost the documented alignment cause after review. Switch location produced incompatible API/Web decisions; neither answered the location. Both channels got the same caption with no supporting page-5 prose.
- Added independent opt-ins for complete same-source quote repair, coverage over supported claims, one bounded regeneration/review, and same-page indexed caption companion. 107 local tests passed; no new live semantic verdict.
- Run r2-strict-review-20261220T222943Z: model prewarm unavailable because Windows detected only C: after restart; missing D:\models, not commit pressure. Restore normal access to the original model store before another live run. Existing eight-case and fresh three-case sets are frozen separately. Fresh manifest r2-fresh-claims-v2.json SHA-256 6a359a05e48451face58b85e2410ac445a1abe0c333909313d98dc20f8d5c566. Original warranty question is a known rubric ambiguity: introductory warranty references original shipment, a numbered condition references purchase. Preserve the old result and manifest; treat any conflict-aware reply according to a separately specified scope.


## CHG-0366 verdict: R2 remains unqualified (22:53 UTC)

Reconnected D: allowed `r2-both-fixes-20261220T223310Z` to complete. 11 matched API/Web pairs, unchanged authorized corpus, stable runtime, no outside evidence or model-budget overrun. Strict review: 7/11, including 2/3 fresh. Four failed cases: Installation Failed (alignment condition lost), RAID and warranty-exclusion (extra incomplete citations), switch location (answer-bearing paragraph missing in both prompts). See raw result, trace and frozen manifest. No further live pass or generalization claim from this run.


## CHG-0367: 113 offline checks pass; replacement candidate in live testing

The separate evidence contract proposes request-local IDs for complete citable source units, an answer-only coverage check after claim rejection, and one bounded same-page body paragraph fallback when a caption/header displaced the relevant text. The switch paragraph was proven present in the original PDF and in another query's indexed trace. The deployment default and previous 7/11 result are unchanged. Run `r2-evidence-contract-20261220T232019Z`; final verification pending for the 11 established cases and three new sealed cases.


## CHG-0368: authenticated R2 replay complete, not qualified

Run `r2-evidence-contract-20261220T232110Z` finished at 23:40 UTC: 14/14 API/Web transport, 11/14 expected answers. On the 11-case common set, expected-answer score moved from 7/11 to 9/11: three earlier issues fixed, one voltage-range regression, and one persistent coverage abstention. New sealed cases 2/3 by expected answer; transmitter-output is a separate retrieval miss, and the passing freight answer adds minor timing wording not stated in the cited clause. Do not claim independent acceptance, promote defaults, or repeat the full live run merely to tune wording.

## CHG-0369 · R2 pipeline parity and selected-profile run · 2026-12-21

**R2 PARTIALLY VERIFIED.** R1-B accepted with documented limitations. The authenticated app and native qualification now dispatch through one governed documentary executor with validated profile precedence and stable inference fingerprints. Production keeps `interactive`.

- Authenticated run `r2-selected-web-20261221T001652Z` completed 12/12, reopened 12/12, and has 12/12 correlated traces. Original quota ledger, 12 requests, recorded five-second experimental IdP recheck, stable runtime, zero resource, encoding or consistency failures. Warm p50/p95 29.330/41.855 s. Reload 5.23 s and minimum free commit 11.56 GiB.
- Strict Web correctness was 2 pass, 7 fail, 3 pending semantic review. The original RAID row fell outside the shortlist and the verifier accepted a 4–20 mA answer from another authorized manual. The hash join establishes exact indexed row losses for the RAID and orange fixture families. R1-B source review confirms the original historical RAID critic false negative. R6 owns the shortlist losses and R7 owns answer relevance and verifier completeness.
- The same-manifest native P6 diagnostic completed 6/6 in each profile, with an A/B median of 14.386/11.798 s. The native corpus has seven documents and the Web corpus has four. Live native-versus-Web parity on identical source generations and strong semantic quality remain open. 468 targeted and security tests passed. See [R2 report](R2_PIPELINE_PARITY.md). P7-S2 remains open. R3 and P7-S3 have no start decision in this run.

## CHG-0370 · matched live native/Web parity · 2026-12-21

**R2 TECHNICALLY VERIFIED — READY FOR R3 VALIDATION.** Run `r2-native-web-20261221T004958Z` completed all five pairs on the exact same four authorized document generations and frozen `interactive` profile. A single normal Keycloak session and quota ledger covered both paths. IdP recheck was zero and the run consumed 10/12 requests in the next available quota window.

Packed context, decisions, claims, citations and model budgets matched in 5/5 pairs. Candidate tails differed, including an order change within the orange rerank prefix with the same candidate set. The exact answer-bearing RAID and orange passages missed both rerank windows at fused ranks 18 and 43. Independent source assessment was 3 correct and 2 incorrect for each path. Native with authentication median 23.487 s, browser-visible median 25.747 s, median paired difference 3.035 s. The follow-up suite passed 116 tests. See [R2 pipeline parity](R2_PIPELINE_PARITY.md). P7-S2 remains open, and R3 waits for owner validation.

## CHG-0371 · R2 owner acceptance · 2026-12-21

**Owner decision** — « ACCEPT R2 WITH DOCUMENTED LIMITATIONS ». Acceptance covers the CHG-0370 live parity evidence. The three correct answers per path, RAID and orange shortlist misses, candidate-order variations, and outstanding P7-S2 latency and correctness objectives retain their documented limits. [Hash-bound acceptance record](../../../data/phase7/s2/recovery/r2-acceptance.json). P7-S2 remains open. R3 awaits separate authorization.

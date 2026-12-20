# MAINTiDOC — Recovery Status (P7-S2)

**Current Stage:** R2–R8 accelerated recovery, team diagnostics and provisional changes tested 2026-12-20.\
**Status:** **`In Progress / NOT QUALIFIED`** — final semantic, latency and human gates remain open.\
**Branch:** `feat/p7-s2-latency-quality`\
**Base HEAD:** `16d6d6e`\
**Scope:** R1/R1-B baseline plus owner-authorized R2–R8 work. No P7-S3, model swap, active-index rebuild, commit, push or sprint closure.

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

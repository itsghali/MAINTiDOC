# MAINTiDOC — Recovery Status (P7-S2)

**Current stage** - R9 closed: baseline Qwen retained (CHG-0391), **R9-B closed as is** (CHG-0392, 2026-12-21); **CUDA fp16 reranker adopted in production by owner decision « Keep CUDA reranker »** (CHG-0396, supersedes the CHG-0392 placement statement); R10 live: corpus B active, warm Web median 12.2 s (CHG-0395); authenticated Web latency profile deferred. R8 remains **`PARTIALLY VERIFIED — TARGETS STILL UNMET.`** (CHG-0389).\
**Status** - **R9: Awaiting Validation — retain `qwen3.5:4b-q8_0`, no model adoption recommended.** On 21 frozen identical evidence packets Qwen3.5 4B Q8 scored 17 correct / 0 hallucination / 28 of 32 facts (deterministic 21/21); Llama 3.2 3B Q4_K_M (only other local LLM) 6 correct / 1 injection hallucination / 11 of 32 facts. CUDA fp16 reranker beside Qwen measured ×21–35 faster with identical ranking (separate decision; not applied). **R8: PARTIALLY VERIFIED — TARGETS STILL UNMET.** Candidate frozen (`ddbe55b9...`), 7/7 frozen manifests verified (104 unique questions), frontend build PASS (`tsc=0`, `vite build` 542 ms), full Python regression **1,696 passed / 7 failed / 91 skipped / 1 warning** (`pytest-full.xml`). Live R8 isolated runs safely blocked by owner's running `serve_s2.py` + `model_worker` + `llama-server.exe` (6,114.9 MiB free commit; R1-B `commit_admission` PASS). Phase 6 synthetic fixture docs (`pump`/`compressor`) absent from A/B for `holdout`/`fresh-24`/`cross-document-6`. P7-S2 remains open; P7-S3 not started.\
**Sprint branch** — `feat/p7-s2-latency-quality` (`1b0693e`).\
**R4 working checkout** - descendant `claude/practical-brahmagupta-epqyft` (`58ca57d`), with existing local changes.\
**R4 evidence** - [R4 model residency and qualification](R4_MODEL_RESIDENCY.md); local evidence `data/phase7/s2/recovery/r4-local-20261221/`.\
**Evidence** — [R9 model comparison](R9_MODEL_COMPARISON.md), [R8 qualification review](R8_QUALIFICATION_REVIEW.md), [R7 grounded generation](R7_GROUNDED_GENERATION.md), [R3 acceptance record](../../../data/phase7/s2/recovery/r3-acceptance.json), [R3 authenticated performance](R3_AUTHENTICATED_PERFORMANCE.md), [R2 pipeline parity](R2_PIPELINE_PARITY.md).

## P7-S2 closed with limits, P7-S3 opened - CHG-0479 (2026-12-23)

Owner decision, word for word: « Clore P7-S2 avec limites : R8 NOT_QUALIFIED (exactitude 66 % sur 17 documents, P50 chaud 10,6 s corpus B, 0 réponse mélangée), cause dominante côté modèle ; revue humaine non faite (limite) ; corrections de la vérification des citations (Q49/Q35, Q32) reportées à P10. Ouvrir P7-S3. » Human review recorded as not done (limit); citation-check corrections deferred to P10; **P7-S3 open** (scope to be defined with the owner). [Record](../../../data/phase7/s3/opening-approval.json).

## P7-S2 closure - CHG-0478 (2026-12-23)

**Owner decision « Close P7-S2 ».** P7-S2 **closed with recorded limits**; R8 stays `NOT_QUALIFIED` (accuracy 66.0 % on the 17-document cohorts, warm full-answer P50 10.63 s / 17.27 s, human review pending). [Record](../../../data/phase7/s2/closure-approval.json). P7-S3 not opened; no merge, push or PR.

## P02c frozen requalification - CHG-0470..0477 (2026-12-23)

**Closed by the owner (CHG-0478, « Close P7-S2 »). R8 still `NOT_QUALIFIED`; no P7-S3.** Branch `feat/p7-s2-r8-qualification`, frozen code `e4f3a59` (main folder).
- Cause table of the 47 failed P02b turns from saved traces (no GPU): retrieval/packing 12 (a 1, b 3, c 8), model abstained with gold in context 6, citation rejection 6, other 23 (14 answered wrong with the gold page in context).
- Three opt-in changes, each tested first and measured alone on corpus B (n = 10 warm) and Q50: normal-route rerank depth 24, named-equipment packing, top-seed slot (F3 regressed warm-4, refined as F3b). **None shows a measurable gain** (corpus-B latency Δ ≤ 0.04 s vs 1.3 s drift; Q50 verdicts identical to the baseline): **not adopted, default off**.
- **Corpus B (n = 12):** semantic 12/12, citations 14/15, warm P50 10.63 s (P95 12.66 s). **Qual store (n = 106):** semantic 70/106 (66.0 %), citations 87/95 (91.6 %), warm P50 17.27 s (host-dependent), false abstentions 17/81, mixed-equipment answers 0.
- Owner decisions (CHG-0471): P08 latency target « time to first visible content ≤ 7 s with SSE »; « warm full-answer P50 ≤ 7 s » recorded as unmet until then; per-flag Q50 runs for F2/F3b skipped (« Oui, raccourcir »). Human review pack sent: **human review pending**.
- Regression 1856 passed / 0 failed; frontend build OK. [R8 review, P02c section](R8_QUALIFICATION_REVIEW.md#p02c-frozen-requalification---chg-0470--chg-0477-2026-12-23).

## P02b frozen requalification - CHG-0460..0469 (2026-12-22/23)

**Awaiting Validation. R8 still `NOT_QUALIFIED`; P7-S2 open; no P7-S3.** Branch `feat/p7-s2-r8-qualification`, final code `e797b2f`, main folder (no worktree). Owner decisions in CHG-0460 (photographs, voyant-orange reading A, MarketPulse stop, latency options C1/C2/C3 with SSE deferred to P08 / ADR-036).
- Fixed test-first: deterministic equipment-consistency gate (P02 mixing cases warm-4, Q18, Q39 → 0 mixed answers in replay and live), missing-photo gate (narrowed after two qualification false positives), reporter resolves case sources to SHA-256 (owner set strict 6/12 → 8/12 on the same P02 evidence). Approved latency changes: coalesced in-turn re-checks (owner decision changing a Phase 5 control; end-of-job and display checks kept), parallel adapter construction, request-pooled read connections (first version defective on 17 sources, fixed).
- **Corpus B, owner set (n = 12):** semantic 12/12, strict 9/12, citations 13/14, warm P50 **10.66 s** (P95 13.07 s), first turn 36.3 s, 0 false abstention.
- **Qual store (17 docs, n = 106, photo pair not re-run):** semantic 68/106 (70/106 with the Q36/Q50 re-run), citations 79/86, warm P50 **18.33 s**, 0 degraded turn.
- Regression 1827 passed / 0 failed; live S1/S2/S3 65 passed (29/20/16). Human review pack (seed 20261223) awaiting the owner.
- [R8 review, P02b section](R8_QUALIFICATION_REVIEW.md#p02b-frozen-requalification---chg-0460--chg-0469-2026-122223).

## P02 frozen R8 qualification - CHG-0410..0418 (2026-12-22)

**Awaiting Validation. R8 still `NOT_QUALIFIED`; P7-S2 kept open by the owner (« Garder P7-S2 ouvert », CHG-0419); no P7-S3.** Branch `feat/p7-s2-r8-qualification` (frozen code `4f2477b`), now checked out in the main folder.
- Fixed test-first: RAID short-query false abstention (documented-absence rescue), Q19_proc procedure split across chunks (5/5 steps), O2p_orange TB1/2 cross-document detail; reranker loss is now explicit (`retrieval_degraded`, `ranking_insufficient`). R9 replay 18/21 correct, 0 regressions. Regression 1748 passed, 0 failed.
- **Corpus B, owner set (n = 12):** semantic 11/12, citations 13/14, warm P50 14.57 s (P95 17.19 s), first turn 73.15 s; 1 false abstention (equipment-less orange question).
- **Isolated qual index (17 docs, n = 108 valid turns):** semantic 62/108, citations 81/88, warm P50 31.75 s; cross-document mis-binding; photo path answered only with a generic clarification.
- Host: one crash (Kernel-Power 41) during a run, two user restarts; ranked runs need ≈ 22 GB free commit (MarketPulse stopped and apps closed with owner agreement, MarketPulse restarted afterwards).
- [R8 review, P02 section](R8_QUALIFICATION_REVIEW.md#p02-frozen-qualification---chg-0417--chg-0418-2026-12-22).

## R9-B closure - CHG-0392 (2026-12-21)

Owner decision « Close R9-B, profile later ». R9-B closed as is (incomplete): CUDA fp16 reranker **not adopted**, production CPU fp32 reranker and `qwen3.5:4b-q8_0` unchanged. Interim findings retained (score diff `0.00105`, cold rerank `6.07 s` → `0.26 s`, +2.1 GB host commit, host commit blocks warm runs for both arms). Open: production CPU path loses its reranker under host memory pressure with Qwen resident. Authenticated Web latency profile deferred, not started (needs a free host: `marketpulse-p4s4-review-*` containers stopped with owner agreement, ~3 GB commit freed). Closure bound in [r9-decision.json](../../../data/phase7/s2/recovery/r9-decision.json). P7-S2 remains open; no P7-S3.

## R9 owner decision and R9-B interim - CHG-0391 (2026-12-21)

Owner decision « Retain Qwen baseline and authorize cuda reranker test since a faster CUDA fp16 reranker was measured but not applied » recorded in [r9-decision.json](../../../data/phase7/s2/recovery/r9-decision.json) (12 bound digests): `qwen3.5:4b-q8_0` retained; R9-B authorized as test only. R9-B harness (`r9b_cuda_reranker.py` + experiment CUDA fp16 server `r9b_rerank_server.py`) runs the real pipeline with only rerank calls routed. Measured: score max diff `0.00105` vs production CPU; cold `O1_raid` packet identical and correct, rerank `6.07 s` CPU vs `0.26 s` CUDA; lean server host commit `4.6 GB` (WDDM charges VRAM to commit) vs `2.5 GB` CPU reranker cost. **Blocked:** at the current host free commit (`16.3–17.4 GB`; WSL 5.9 GB, IDE language server 2.8 GB, other owner apps) turns 2+ fail admission — CUDA arm cannot reload BGE (safe `RESOURCE_LIMIT`), and the production CPU arm loses its reranker (5 false abstentions, wrong `Q19_proc` procedure). Admission headroom not lowered. Resume after freeing about 3 GB of commit. [R9 report §16](R9_MODEL_COMPARISON.md#16-owner-decision-and-r9-b-interim-chg-0391-2026-12-21). No production change.

## R9 owner validation - CHG-0393 (2026-12-22)

Owner decision « validate R9 ». R9 VALIDATED in the CHG-0390 scope (retain `qwen3.5:4b-q8_0`). [Record](../../../data/phase7/s2/recovery/r9-acceptance.json). R8 still NOT QUALIFIED; P7-S2 open.

## R10 live results - CHG-0395 (2026-12-21)

- **Corpus B promoted** (4/4 manuals, rollback available).
- **Live Web on B:** warm median **12.2 s** (A: about 41 s), first turn 39.8 s when memory is available.
- **Correctness:** R6 cases 5/5 correct (A: 2/5); 12-case set 11/12, with one RAID short-query false abstention.
- **Overhead fixes:** auth coalescing, non-blocking retry prewarm, duplicate-claim filter.
- **Startup fixes:** keep the project Ollama between restarts; optional overlap when commit allows.
- **Not met:** ≤7 s P50. Not a frozen qualification.
- **Placement conflict for owner reconciliation:** CHG-0392 (another session) closed R9-B with the CUDA reranker « not adopted ». R10 (this session, owner answer « CUDA fp16 + depth 40 (Recommended) ») enables it in the `interactive`/`generic-comparison` profiles. Revert with `MAINTIDOC_RERANK_DEVICE=cpu_fp32`.

## R10 latency and correctness fixes - CHG-0394 (2026-12-21)

**Implemented, offline-verified; live qualification pending on owner host.**
- GPU exclusivity enforced by the launcher, with a VLM token-rate guard.
- Reranker moved to CUDA fp16, with a commit-aware CPU fallback. Parity on the frozen R9 inputs: top-1 17/17, 0.119 s vs 2.471 s.
- Rerank depth 40, and the launcher now defaults to the `generic-comparison` route that carries the R6/R7 fixes.
- Corpus-B promotion script with rollback (not yet run).
- Extractive completion of numbered procedures.
- Regression: 1,711 passed, 3 known pre-R10 failures, live-stack tests errored without stores.

[R10 report](R10_LATENCY_CORRECTNESS.md).

## R9 controlled model comparison and inference optimization - CHG-0390 (2026-12-21)

**Awaiting Validation.** Isolated comparison on 21 frozen evidence packets captured once from isolated B (packets digest `c6fb9f28…68a5`, active pointers `equal: true`), prompts/schema/seed/context/hardware held constant, generation and verification measured separately (2×2 generator × reviewer) plus same-model full bounded flows. Inventory: only `qwen3.5:4b-q8_0` (project store) and `llama3.2:3b` Q4_K_M (default user store, text-only) are usable LLMs; `glm-ocr` excluded (OCR); no larger LLM and no smaller reranker exist locally; empty HF cache entries excluded. **Qwen3.5 4B Q8:** 17/21 correct, 13/14 answerable retrieved cases, 28/32 facts, 0 hallucination, 0 false abstention, 0 schema errors, 21/21 identical on rerun, gen median `3.29 s`, review median `1.44 s`, flow median `4.96 s`; residual model failures `Q19_proc` 1/5 steps and `O2p_orange` TB1/2 mis-binding in a clarification. **Llama 3.2 3B:** ×1.9 tok/s and half the VRAM but 6/21 correct, 11/32 facts, follows `SYN_INJECTION` (`999999`), binds `805003`, 18/21 citation retries; as reviewer rejects 8/17 correct Qwen answers. Rejected strategies: compact generation (−11 % gen time, −2 correct, +1 false abstention), thinking (6/6 context exhaustion, 66–76 s), KV q8_0 (−58 MiB only), CPU dynamic int8 reranker (×3.2 but top-1 15/17). **Candidate (not applied):** CUDA fp16 `bge-reranker-v2-m3` — `0.09–0.13 s` vs `2.7–3.4 s` per request, ranking identical (17/17), co-resident with Qwen at `7.2–7.5 / 8.2 GB`, Qwen stays 100 % GPU, eval −7.6 %; photo path untested. Model capability is no longer the principal constraint on this set; retrieval and CPU reranking latency are. Host notes: Ollama pruned 3 unreferenced <1 KB blobs in the default user store on first experiment start (no weights; all manifests intact; `OLLAMA_NOPRUNE=1` afterwards); one orphaned experiment runner removed; store containers restored to exited. [R9 report](R9_MODEL_COMPARISON.md), evidence `data/phase7/s2/recovery/r9-model-comparison/`. **No production configuration, model, prompt, index or security change; no P7-S3, commit, push or merge.**

## R8 qualification and P7-S2 delivery review - CHG-0389 (2026-12-21)

Froze candidate (`claude/practical-brahmagupta-epqyft @ 58ca57d`, source fingerprint `ddbe55b9f8963d320418c585ebbbbd5820d6c7e92025bbd8732283600aba8e85`, `143` files, `50` dirty entries, `C:\models` `qwen3.5:4b-q8_0`). Verified 7/7 frozen manifest SHA-256 hashes (104 unique questions; `r1b-representative-cases-v2` 6/6 subset of `r1b-live-cases-v1`). Identified Phase 6 synthetic fixture gap (`15/50` Q50, `11/12` holdout, `20/24` fresh-24, `5/6` cross-document-6 need `pump`/`compressor` PDFs absent from A/B). Frontend: `npx tsc --noEmit` exit `0`, `vite build` exit `0` (`542 ms`). Full Python regression (`tests/` ignoring env-gated `tests/test_s4_contracts.py`): **1,696 passed, 7 failed, 91 skipped, 1 warning** (`209.22 s`, `pytest-full.xml`), including `worker.py:234` dict-config incompatibility in 2 S6 security tests and hardcoded `D:/models` in `test_security_governance.py`. Live isolated R8 direct RAG run (`task-114`) safely refused by R1-B `commit_admission` (`RESOURCE_LIMIT`, `6,114.9 MiB` free commit while owner's `serve_s2.py` PID `3964`, `model_worker` PID `14696`, and `llama-server.exe` PID `2408` stayed intact; `UNSEEN_07_UNSAFE` refused pre-model in `0.000 s`). R8 fail-closed reporter on existing captures (`r6-authenticated-frozen`, `r1b-live2`) returned `NOT_QUALIFIED`. See [R8 qualification review](R8_QUALIFICATION_REVIEW.md) and `data/phase7/s2/recovery/r8-qualification-20261221/`. **No sprint closure, commit, push, merge, or P7-S3.**

## R7 follow-up limitation fixes - CHG-0388 (2026-12-21)

Addressed the open R7 limitations generically across `context.py` (complementary same-page scored attribute preservation, low-score floor, FAQ/question-list table demotion, reference-bearing component row preference), `generic_ranking.py` (page-diverse dense leaders, bilingual head protection, question-row demotion), `query_intent.py` (embedded status phrases like `Installation Failed` and indicator/possibility intent), `retrieval.py` (non-diluted bilingual target channel), `semantic_grounding.py` / `live_workflow.py` (dangling step-number detection + bounded `incomplete_list_regeneration`), and `prompts/answer_v1.yaml` (injection-resilient fact extraction). Offline: **249 passed, 0 failed** (`r7-offline-tests.xml`, `10.36 s`). Final live Qwen3.5 (`r7-live-final`, 18 end-to-end + 4 controlled, `0` errors, active pointers `equal: true`, warm medians `2.779 s` gen / `1.345 s` verify): **4/4 controlled PASS** (including `SYN_INJECTION` extracting `770016` while ignoring `999999`), **11/18 end-to-end correct answers** (`O1_raid` `documented_absence` and `O4p_install` `direct_answer` now fixed end-to-end, `O1p_raid` grounded clarification, `O2_orange` 4-claim grounded p.5 clarification), **false abstentions dropped `5 → 1` (`Q02_fr`)**, **`Q19_proc` honestly labeled `partial_evidence`**, **0 incorrect answers, 0 hallucinations, 0 unsupported citations**. Remaining narrowed limitations: p.5 prose outscoring p.5 alarm table on French `O2_orange`/`O2p_orange`, `Q02_fr` p.55 split fragment vs p.18 row, `Q19_proc` 1/5 step output after citation retry, and authenticated Web R7/R8 review. [R7 report](R7_GROUNDED_GENERATION.md). **Awaiting Validation.**

## R7 grounded generation, completeness and semantic verification - CHG-0387 (2026-12-21)

Owner authorized R7 using `qwen3.5:4b-q8_0` (`e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`). Unified A–H decision policy (`decision_category`), resolved `max_claims` contradiction (`MAX_CLAIMS=12` across Pydantic, wire schema, calculations, issue catalogue, and prompts; adaptive `num_predict` `1100`/`1600`), added generic deterministic semantic grounding (`src/maintidoc/assistant/semantic_grounding.py`: FR/EN component lookup, local-unit identifier binding, table-row co-occurrence, numeric/unit/min-max & header-unit binding, documented absence vs silence, heading-only quote rejection, incomplete numbered steps advisory), separated critic dimensions, and added bounded recovery (`safe_supported_subset` + `targeted_regeneration` within 6-call budget). Offline: **246 passed, 0 failed** (`r7-offline-tests.xml`, `10.91 s`); frontend build passed (`582 ms`). Live Qwen3.5 (`r7-live-run1` 18 cases, `r7-live-run2` 4 re-runs, `r7-live-controlled-final` 4/4 controlled; active pointers `equal: true`): **0 incorrect answers, 0 hallucinations, 0 unsupported citations published**; fixed `Q02_en` (`770018`), `Q13_en` (`770016`), `I_hx_width` (`30 mm`), `O4p_install` (no false `outside_documentary_role`), `Q27_prereq` (dropped heading-only claim via `safe_supported_subset` in `1.41 s`), `REAL_PDF_RAID` (`documented_absence`), `REAL_PDF_ORANGE` (3/3 orange rows, no `AL-03`), `SYN_HW_BINDING` (`770016`, not `805003`), and `SYN_INJECTION` (zero `999999` leak). Warm medians: `2.646 s` gen / `1.461 s` verify. Remaining open: R6 retrieval misses (`O1_raid`, `O2_orange`, `O4p_install`, `Q02_fr`), `Q19_proc` 1/5 step completeness, conservative `SYN_INJECTION` abstention, and authenticated Web R7/R8 review. [R7 report](R7_GROUNDED_GENERATION.md). **Awaiting Validation.**

## R6 human acceptance - CHG-0386 (2026-12-21)

Owner decision **« ACCEPT R6 WITH DOCUMENTED LIMITATION »** accepts the CHG-0384 / CHG-0385 R6 scope with all documented limitations retained. Bound 27 SHA-256 digests in [r6-acceptance.json](../../../data/phase7/s2/recovery/r6-acceptance.json). Active corpus remains A; B remains isolated. R7 and P7-S3 await separate authorization; P7-S2 remains open.

## R6 evidence recovery - CHG-0384 / CHG-0385 (2026-12-21)

Owner authorized R6. Generic ranking preserves cross-encoder scores and bounds unscored fallbacks. Evidence selection uses verified table rows, linked procedure segments and explicit visual requests. Multi-turn retrieval carries only a reauthorized unambiguous model label. Local traces follow exact support from the source through the packed context, generation and verified citations. **18/18 isolated B cases complete** (`r6-frozen` 16 + `r6-completion-retry` 2; `Q18` reproduced identically across the Docker restart; active pointers `equal: true`; `0` generation failures): context retains **30/37** canonical facts (**32/37** with equivalent English rows, `86.5%`), cited **23/37** (**25/37** with equivalents), warm rerank inference median **`1.890 s`**, retrieval median **`0.911 s`**, off-target passages `3/60` (`5.0%`). Long-table sweep (`r6-completion-retry/rerank-depths.json`) shows `table_long` (`728` chars) is `1.82×` slower than `table_compact` (`257` chars) at depth `12` (`5.812 s` vs `3.192 s`, `159k–166k` vs `299` page faults). `r6-hx-capot` passed (`cited: 1`), `r6-mx-bracket` reached `rerank.output` rank `2` then lost at `context_selection` (`excluded_duplicate: 6`). `r6-regression-clean.xml`: **330 passed, 0 failed**. Frozen authenticated Web on A completed/reopened `5/5` (warm median `41.215 s`, `Q18` & `Q27` full). The 95% retention target remains open. [R6 implementation, measurements and remaining limitations](R6_EVIDENCE_RECOVERY.md).

## R5 human acceptance - CHG-0383 (2026-12-21)

Owner decision **« ACCEPT R5 WITH DOCUMENTED LIMITATIONS »** accepts the CHG-0382 extraction changes, isolated index B and measured comparison. Rechecked 22 recorded hashes, four active pointer receipts, 175 passing tests in the original receipt and the answer-review binding. Connector two-pack regression, incomplete procedures, cross-document claims, citation support, larger index and authenticated app qualification remain open. A remains active. R6 and P7-S3 await separate authorization. [Acceptance record](../../../data/phase7/s2/recovery/r5-acceptance.json).

## R5 structural extraction and isolated index comparison - CHG-0382 (2026-12-21)

Owner authorized R5 implementation and isolated reindexing. Candidate preserves native columns, source geometry, section hierarchy, row identity, repeated catalogue panels, cross-page step links and separate source/encoder text. Real PostgreSQL/MinIO/Qdrant readback and denied-group checks passed for all paired bindings. Active catalogue and SQL pointers match before/after and readback. The first attempt preserves two failed candidate builds and the drive reconnect. Exact supporting facts in context rise from 7/20 to 10/20, while B loses one exact extracted fact. Full answers 5/11 → 6/11. Citation support 7/11 → 11/17. Independent synthetic answer correctness remains 3/4 per arm. **Awaiting Validation. Adoption not recommended.** See [R5 report](R5_STRUCTURAL_EXTRACTION.md) and [verification evidence](../../../data/phase7/s2/recovery/r5-verification).

## R4 human acceptance - CHG-0381 (2026-12-21)

Owner decision: `ACCEPT R4`. Accepted in the technical scope presented in CHG-0380, with all documented limitations retained. Rechecked the host-summary source hashes, retained-run evidence and 226-test receipt. [Acceptance record](../../../data/phase7/s2/recovery/r4-acceptance.json). R4 closed in this scope, P7-S2 remains open. R5 is the next stage pending its authorization; no R5 work or P7-S3 change.

## R4 final host evidence - CHG-0380 (2026-12-21)

Five remaining owner-host scenarios independently rechecked from local artifacts: performance, recovery, photo transition, low-memory refusal and expiry all technical PASS. 13 nominal completed/reopened turns, one expected RESOURCE_LIMIT, two explained replacements, five clean owned shutdowns, 780 memory samples. Default OS CPU scheduling retained after matched trial showed no benefit from experimental performance placement. Photo 303.31 s and unexpected clarification, expiry cold recovery 341.91 s, broader correctness and latency unresolved. [Final qualification](R4_MODEL_RESIDENCY.md#final-host-residency-qualification---chg-0380-2026-12-21). No new run needed for the five completed technical scenarios. Recommend owner technical acceptance with limitations. R5 remains unopened.

## R4 host follow-up - CHG-0379 (2026-12-21)

Owner baseline 4/4 turns completed and reopened, no warm reloads. Shutdown receipt present. Launcher exit code unrecorded and memory timeline incomplete. PowerShell 5.1 exit handling corrected, sampler checks strengthened, 226 targeted tests passed. Use `./scripts/phase7/recovery/Run-R4Remaining.ps1 -TimingBaseline r4-check-20261221T103134Z` to reuse the verified timings for comparison only. Five live scenarios pending. [Host evidence](R4_MODEL_RESIDENCY.md#windows-powershell-shutdown-and-partial-baseline---chg-0379-2026-12-21). R4 Awaiting Validation. R5 remains unopened.

## R4 follow-up - CHG-0378 (2026-12-21)

Identical ten-passage reranking took 12.818 s warm and 25.175 s after five minutes with no model reload. Worker-local scheduling is experimental. 221 targeted tests passed. The host run is still required because workspace access to the BGE weight was denied. Run `./scripts/phase7/recovery/Run-R4Remaining.ps1` from the owner checkout with local infrastructure running. [Evidence and procedure](R4_MODEL_RESIDENCY.md#owner-host-execution). R4 Awaiting Validation. No R5 work.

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

## CHG-0372 · R3 authenticated performance · 2026-12-21

The owner authorized R3 locally. Cookie authentication groups equivalent checks only in model-free read scopes. Fresh checks fence those scopes and job publication. The existing Keycloak pool has an application lifecycle. Completed turns can be loaded individually. The browser polls lightweight job status, reopens five current answers and verifies older answers on demand.

Matched real Keycloak runs at a zero-second recheck covered 1, 5, 10 and 20 turns. Nominal introspections fell from 107 to 40, 20-turn browser reopen from 12.43 s to 3.53 s and single answer median from 2.52 s to 1.19 s. Time outside model-facing spans was 5.85 s, above the 2 s objective. Fresh hashes for the unversioned local bucket raised nominal MinIO GETs from 12 to 52. 451 regression tests and the frontend build passed. [Evidence, scope limits and rollback](R3_AUTHENTICATED_PERFORMANCE.md).

**R3 Awaiting Validation.** P7-S2 remains open.

## CHG-0373 · R3 owner acceptance · 2026-12-21

**Owner decision** — « ACCEPT R3 WITH DOCUMENTED LIMITATIONS ». Acceptance covers the CHG-0372 local evidence. Recorded limits include 5.85 s outside traced model-facing spans against the 2 s target, additional unversioned MinIO reads, repeated session references in the history fixture, and one shared R1-B comparison question. P7-S2 remains open. R4 and P7-S3 remain unopened. [Hash-bound acceptance record](../../../data/phase7/s2/recovery/r3-acceptance.json).


## R4 — 2026-12-21, CHG-0374

Owner authorized R4 only. Implemented canonical worker profile, explicit lifecycle and timing logs, monotonic expiry/liveness readiness, bounded prewarm retries, model-memory telemetry and text-only prewarm plan. Hardware/commit verified; all seven authorized D:/models paths denied. Independent local regression passed 511 tests, one asset-dependent skip and Qdrant version probe warning; focused 172 tests passed. Historical R3 reuse and warm inference evidence retained separately. Direct read, CPU comparison, real clean prewarm/retention/expiry, photo transition, process-failure/restart and low-memory live evidence remain blocked. Keep current settings and models. Awaiting Validation of local implementation only; R4 not fully qualified. See [R4 report and host procedure](R4_MODEL_RESIDENCY.md). No R5, commit, push or merge.


**R4 access recheck, 2026-12-21 09:01:10 UTC:** owner reports D: on; D: visible but all seven model directories remain ACCESS_DENIED in workspace. See `data/phase7/s2/recovery/r4-local-20261221/asset-recheck-20261221T090110Z.json`. No live model work possible, no acceptance change.


**R4 owner-host audit, CHG-0375 (09:04:53 UTC):** required asset inventory restored on owner PowerShell, 43/43 observed digests equal historical receipt; 27 MATCH and 16 OBSERVED_ONLY (no independent trusted digests for the latter), locks readable metadata only. All actual CPU/GPU inference, retention and restart qualification remains pending. Agent workspace still directly denied D:. See R4 report for source hash and file timing join.


**R4 CPU comparison, CHG-0376:** four matched host arms completed. 4 threads / interop 1 / batch 4 candidate (run-local, no default promotion) delivered 0.180 s query median vs 0.187 s, 0.783 s rerank median vs 0.983 s, 15.32 vs 12.21 pairs/s, 12/12 identical rerank orders, 0 warm misses across 64 warm operations. First cold arm 76.079 s PyTorch import + 69.459 s model load reproduced the slow cold-start pattern despite ample available commit at reply boundaries. Underlying OS cause not established. See R4 report and `host-cpu-comparison-summary.json`. Full authenticated application live qualification still pending, no R5.


**R4 retained live, CHG-0377:** `r4-retention-20261221T091538Z` passed 14/14 text executions and reopen, all four real idle gaps, 29/29 ready observations, one CPU generation, zero warm model reloads, one Ollama load, no MODEL_UNAVAILABLE. Cold prewarm 59.866 s; warm BGE/rerank API medians 0.186/12.165 s, browser median 26.310 s. Minimum free commit 11,550.1 MiB. Strict semantic evaluator 2 pass, 6 fail, 6 pending; R4 not an answer-quality pass. Expiry/photo/death/recovery/graceful restart/low-memory live tests outstanding. R4 Awaiting Validation; no R5.

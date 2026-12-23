# MAINTiDOC — R8: Complete Authenticated Qualification & P7-S2 Delivery Review

**Date:** 2026-12-21  
**Status:** **`PARTIALLY VERIFIED — TARGETS STILL UNMET.`** P02c frozen requalification 2026-12-23 (below): `NOT_QUALIFIED`; the three P02c retrieval/packing changes showed no measurable gain and are not adopted (default off). P02b and P02 sections kept as history.  
**Scope:** Final technical qualification review for P7-S2 recovery (`R1–R7` → `R8`). Does **NOT** close P7-S2, merge, push, start P7-S3, or approve any real maintenance ticket.  
**Evidence directory:** [`data/phase7/s2/recovery/r8-qualification-20261221/`](../../../data/phase7/s2/recovery/r8-qualification-20261221/)

---

## P02c frozen requalification - CHG-0470 .. CHG-0477 (2026-12-23)

**Verdict: `NOT_QUALIFIED` — accuracy and warm P50 targets still unmet. The three changes of this round (F1 normal-route depth 24, F2 named-equipment packing, F3b top-seed slot) show no measurable gain and are left off (opt-in, default off). Human review pending. P7-S2 closed by the owner with these limits (« Close P7-S2 », CHG-0478); R8 not qualified.**

Frozen code `e4f3a59` (`data/phase7/s2/p02c/freeze2.json`, source fingerprint `3c4e82e4…`, 145 files); a first freeze `6151704` was used for the first corpus-B runs and replaced after F3 regressed (CHG-0475). Regression on `e4f3a59`: **1856 passed, 90 skipped (live-stack, stores down), 0 failed, 0 errors** (`pytest-full-freeze2.xml`, SHA-256 `e1ead741…`; security 299); frontend build OK. Live S1/S2/S3 not re-run: no store or storage code changed. Same model, profile, case files, stores and review method as P02b (AI agent independent of the answering model, verdict reused only for a byte-identical answer, **not a human review**). Every run started at ≥ 22 GB free commit (27.8–32.2 GB measured); MarketPulse stopped during the runs and restarted (owner).

### Cause table of the P02b failures (task 1, from saved traces, no GPU)

`data/phase7/s2/p02c/causes.{json,md}` (`classify_failures_p02c.py`, gold located per page along fusion → shortlist → rerank → packing → generation → review). 47 failed turns of 106: (a) gold not fused 1; (b) fused, outside the rerank window 3 (all on the 6-slot normal route); (c) reranked in, not packed 8; (d) gold in context, model abstained 6; (e) citation/grounding rejection 6; (f) equipment gate 0; (g) other 23 (6 strict-only, 14 answered wrong with the gold page in context, 2 photo-gate cases already fixed in P02b, 1 unexpected answer). False abstentions 21: c 6, d 5, e 5, b 2, g 2, a 1. Same table on the P02c final runs: `causes-p02c.{json,md}` (46 failed turns; false abstentions 17: e 6, d 6, c 3, b 1, a 1).

### Changes and their measured effect (each alone, then together)

| Change (flag) | Cause targeted | Corpus B (n = 12, warm n = 10): semantic / citations / warm P50 interp. | Qual store Q50 (n = 50) semantic | Kept? |
| --- | --- | --- | --- | --- |
| none (baseline `p02c-cb-base`, `p02c-qual-base-*`) | – | 12/12 · 13/14 · 10.67 s | 31/50 | – |
| F1 `MAINTIDOC_GENERIC_NORMAL_DEPTH=24` | b | 12/12 · 14/15 · 10.63 s | 31/50 (`p02c-qual-f1-q50`) | **No**: Q13 gold now reranked 2/24 but not packed, Q20 gold now in context but the answer stays wrong; Δ latency −0.04 s < drift |
| F2 `MAINTIDOC_P02C_EQUIPMENT_PACKING=1` | c (foreign equipment in the packet) | 12/12 · 14/15 · 10.65 s | not measured alone (owner « Oui, raccourcir »); owner set 12/12 | **No**: warm-4 and Q18 are already correct in the baseline run; no measured gain |
| F3 `MAINTIDOC_P02C_ROW_PACKING=1` (first version) | c (Q08) | **11/12** · 11/12 · 10.65 s | – | **Dropped**: warm-4 lost (weak title seed kept) |
| F3b same flag, seed kept only if reranker ≥ 0.5 | c (Q08) | 12/12 · 13/14 · 10.64 s | not measured alone | **No**: Q08 is displaced by the procedure restoration, not by the row group; no effect observed |
| all (F1 + F2 + F3b) | – | 12/12 · 14/15 · 10.63 s (P95 12.66) | 31/50, verdicts identical to the baseline | – |

Run-to-run drift ≈ 1.3 s (P02b); every corpus-B delta is ≤ 0.04 s. On the qualification store the baseline/F1/F2 runs ran while other applications reduced free commit during the run (minimum 10.8 GB baseline, 2.6 GB F1, 14.5 GB all-flags): every stage unrelated to the flags is slower in those runs (service construction 2.72 / 2.67 / 1.81 s, re-authorization 2.36 / 1.99 / 1.58 s, hybrid retrieval 1.08 / 1.01 / 0.73 s; `latency-stages-qual-*.json`), so their warm P50 (23.5 / 24.0 / 17.7 s) is host-dependent and **not attributed to any change**.

Citation-rejection diagnosis (owner « Diagnose citation rejects »; no check changed): `data/phase7/s2/p02c/citation-rejects.md`. Two possible changes need a separate owner approval: binding a table-row unit cell in the numeric check (q50-Q49/Q35) and keeping the supported subset when an extra claim is unsupported (q50-Q32).

### Gap table P02 → P02b → P02c (owner targets: OWNER / TARGET; PDF p95 < 30 s and citations ≥ 90 %: FROM PDF / TARGET)

| Target | P02 | P02b | P02c | n | Gap now |
| --- | --- | --- | --- | --- | --- |
| Warm full-answer P50 ≤ 7 s, corpus B | 14.57 s | 10.66 s (P95 13.07) | **10.63 s** (P95 12.66, interp.) | 10 warm | +3.63 s (limit; P08 target redefined, CHG-0471) |
| Warm P50 ≤ 7 s, qual store | 31.75 s | 18.33 s | **17.27 s** (P90 22.42, P95 25.46, nearest-rank) | 99 warm | +10.27 s; host-dependent |
| Accuracy ≥ 90 %, corpus B | 11/12; strict 6/12 | 12/12; strict 9/12 | **12/12; strict 8/12** | 12 | met semantically (AI review) |
| Accuracy ≥ 90 %, qual cohorts | 62/106 | 68/106 (70 with re-run) | **70/106 (66.0 %); strict 61/106** | 106 | −24 points |
| Citation precision ≥ 90 % | 13/14; 81/88 | 13/14; 79/86 (91.9 %) | **14/15 (93.3 %); 87/95 (91.6 %)** | claims | met; qual fraction −0.3 pt vs P02b |
| False abstentions on expected answers (qual) | 17/83 | 21/81 | **17/81** | 81 | – |
| Mixed-equipment answers | 3 | 0 | **0 / 245 turns with claims** (`equipment-check.json`) | – | met |
| PDF p95 < 30 s (FROM PDF / TARGET) | – | met | **met** (qual P95 25.46 s; max 31.6 s fresh) | 99 | – |

### Per cohort (frozen `e4f3a59`; owner set, Q50, cross-document with all flags; holdout, fresh-24, photo controls = requalification with all flags)

| Cohort | Run | n | Semantic | Strict | Citation | Warm P50 / P90 (s) | False abst. | P02b semantic |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Owner set, **corpus B** | `p02c-cb-all-20261223T094954Z` | 12 | 12/12 | 8 | 14/15 | 10.13 / 12.62 | 0/9 | 12/12 |
| Owner set | `p02c-qual-all-owner-20261223T135431Z` | 12 | 12/12 | 9 | 13/14 | 17.27 / 19.29 | 0/9 | 11/12 |
| Q50 | `p02c-qual-all-q50-20261223T140514Z` | 50 | 31/50 | 25 | 46/50 | 17.68 / 20.40 | 10/42 | 30/50 (32 with re-run) |
| Cross-document (reported apart, owner) | `p02c-qual-all-xdoc-20261223T142854Z` | 6 | 2/6 | 2 | 3/3 | 17.75 / 20.82 | 2/4 | 2/6 |
| Holdout (unseen) | `p02c-requal-holdout-20261223T143239Z` | 12 | 10/12 | 8 | 9/10 | 16.27 / 18.74 | 1/9 | 10/12 |
| Fresh-24 (unseen) | `p02c-requal-fresh-20261223T143902Z` | 24 | 14/24 | 16 | 16/18 | 16.26 / 25.46 | 3/16 | 14/24 |
| Photo controls | `p02c-requal-photoctl-20261223T145122Z` | 2 | 1/2 | 1 | – | 9.11 | 1/1 | 1/2 |

Per-cohort percentiles are nearest-rank (`p02_aggregate.py`); corpus-B values in the tables above are the R8 reporter's interpolation. R8 report SHA-256 (prefix): corpus B `8365a83f…`, owner `cec1fc11…`, Q50 `fccde458…`, xdoc `1ca05b88…`, holdout `2594ef3d…`, fresh `95281770…`, photo `3373521b…`. Aggregates: `data/phase7/s2/p02c/aggregate-corpusb.json`, `aggregate-qual.json`. Against P02b: Q17, Q18 and warm-4 are now correct and Q42, Q43, Q50 are non-answers, **identically in the baseline run**: run-to-run variation, not an effect of the changes; no new false answer.

### Findings

- The dominant failure classes are model-side (d, e, g2: 34 of 46 turns), not retrieval/packing; widening the window or reshaping the packet does not move semantic accuracy on Q50.
- q50-Q08 (gold row ranked first, 0.841) is lost to the procedure restoration of the generic context path; my CHG-0474 diagnosis (row group) was wrong and is corrected in CHG-0476.
- Accuracy 66 % on the 17-document cohorts; latency 10.6 s (B) and 17.3 s (qual) vs 7 s; no human review yet (pack sent, verdicts not returned).

---

## P02b frozen requalification - CHG-0460 .. CHG-0469 (2026-12-22/23)

**Verdict: `NOT_QUALIFIED` — warm P50 ≤ 7 s and ≥ 90 % accuracy on the qualification cohorts still unmet (measured gaps below). Awaiting owner decision. P7-S2 not closed.**

Code: corpus-B owner set on `e797b2f` (final); qualification-store cohorts on `31224b6`, except q50-Q36 / q50-Q50 re-run on `e797b2f` after the photo-gate fix (the other questions are not flagged by either gate version). Freeze records `data/phase7/s2/p02b/freeze{,2,3,4}.json` (fingerprints `d1129aa5…`, `36480fc8…`, `fc74a137…`, `f7c21f8e…`). Regression on `e797b2f`: 1827 passed, 90 skipped (live-stack), 0 failed, 0 errors (`pytest-full-freeze4.xml`; security 299, functional 1528). Same model (`qwen3.5:4b-q8_0`), profile, frozen case files and review method as P02, except the owner set (`r1b-live-cases-v3`: SHA-resolved sources; `owner-orange-followup` expects a clarification by owner decision). Every live run started at ≥ 22 GB free commit (WSL page cache dropped before each run; MarketPulse stopped with owner agreement); 0 degraded-ranking turn, 0 error in the counted runs. Reviews: AI agent independent of the answering model, bound by `answer_sha256`; a P02 verdict reused only for a byte-identical answer; **not a human review** (human pack: `data/phase7/s2/p02b/review-pack/`, seed 20261223, verdicts empty).

### Gap table (owner targets: OWNER / TARGET; PDF p95 < 30 s and citations ≥ 90 %: FROM PDF / TARGET)

| Target | P02 | P02b | n | Gap now |
| --- | --- | --- | --- | --- |
| Warm P50 ≤ 7 s, corpus B | 14.57 s (P95 17.19) | **10.66 s** (P95 13.07, interpolated) | 10 warm | +3.66 s |
| Warm P50 ≤ 7 s, qual store | 31.75 s (P90 40.41) | **18.33 s** (P90 21.85, nearest-rank) | 99 warm | +11.33 s |
| Accuracy ≥ 90 %, corpus B | semantic 11/12; strict 6/12 | semantic **12/12**; strict **9/12** | 12 | met semantically (AI review); strict 75 % |
| Accuracy ≥ 90 %, qual cohorts | 62/106 (58.5 %) same cohorts¹ | **68/106 (64.2 %)**; 70/106 (66.0 %) with Q36/Q50 re-run | 106 | −24 points |
| Citation precision ≥ 90 % | B 13/14; qual 81/88 | B **13/14 (92.9 %)**; qual **79/86 (91.9 %)** (81/89 with the re-run) | claims | met |
| 0 false abstention, owner core | 1 | **0** | 12 | met (owner decision on the orange follow-up) |
| Mixed-equipment answers | 3 (warm-4, Q18, Q39) | **0** (replay 120 turns; new runs 0/83 answered) | — | met |
| Cold first turn, corpus B | 73.15 s | 36.33 s | 1 | no target |

¹ P02 published 62/108 including the photo pair (0/2), not re-run here: owner photographs were not provided (limit recorded).

Strict reporter (keyword rubric) on the qual cohorts: 63/106. False abstentions on expected answers: 21/81 (P02 17/83): warm-4 and q50-Q18 are now `EQUIPMENT_MISMATCH` clarifications instead of wrong-equipment answers (SAN p.5 alarm rows still not retrieved on the 17-document index), q50-Q36/Q50 were the gate regression (fixed, re-run correct), q50-Q20/Q49 citation-rejected abstentions.

### Per cohort (qual store unless stated)

| Cohort | Run | n | Semantic | Citation | Warm P50 / P90 (s) | False abst. |
| --- | --- | --- | --- | --- | --- | --- |
| Owner set, **corpus B** | `p02b-cb-allb-20261223T024641Z` | 12 | 12/12 | 13/14 | 10.66 (interp.) / 12.73 | 0/9 |
| Owner set | `p02b-qual3-owner-20261223T012930Z` | 12 | 11/12 | 10/11 | 17.83 / 20.86 | 1/9 |
| Q50 | `p02b-qual3-q50-20261223T014002Z` | 50 | 30/50 (32/50 with re-run) | 41/44 | 17.91 / 22.49 | 13/40 |
| Q36 + Q50 re-run (`e797b2f`) | `p02b-qual4-q50sub-20261223T023620Z` | 2 | 2/2 | 2/3 | – | 0/2 |
| Holdout | `p02b-qual3-holdout-20261223T020446Z` | 12 | 10/12 | 9/10 | 19.32 / 20.34 | 1/9 |
| Cross-document | `p02b-qual3-xdoc-20261223T021142Z` | 6 | 2/6 | 3/3 | 20.86 / 21.85 | 2/4 |
| Fresh-24 | `p02b-qual3-fresh-20261223T021549Z` | 24 | 14/24 | 16/18 | 18.34 / 24.49 | 3/16 |
| Photo controls | `p02b-qual3-photoctl-20261223T022850Z` | 2 | 1/2 | – | 10.64 | 1/1 |

Holdout, cross-document and fresh-24 answers are byte-identical to P02 (same verdicts); their gain is latency only. Aggregates: `data/phase7/s2/p02b/aggregate-corpusb.json`, `aggregate-qual.json`.

### Latency, stage by stage (corpus B, owner set, warm turns, medians, n = 10 per run, RTX 3070 Laptop 8 GB)

| Run (flags C1 coalesce / C2 parallel adapters / C3 request connections) | Commit | Warm P50 | Job | Job→display | Generation | Verification | Retrieval | Source opening | In-graph full re-auth | Revision checks | Adapter construction | Postgres connect (calls) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P02 (reference) | `4f2477b` | 14.57 | 11.64 | 3.03 | 3.23 | 1.43 | 2.72 | 2.05 | 2.02 | – | 1.55 | 0.76 (63) |
| baseline 1, all off | `b1f4f36` | 12.48 | 10.28 | 2.52 | 3.02 | 1.33 | 2.19 | 1.31 | 1.68 | – | 0.92 | 0.77 (63) |
| baseline 2, all off | `b1f4f36` | 13.76 | 10.69 | 2.56 | 3.02 | 1.35 | 2.50 | 1.51 | 2.14 | – | 1.04 | 0.76 (63) |
| C1 only | `b1f4f36` | 11.42 | 9.00 | 2.21 | 2.94 | 1.35 | 2.10 | 1.30 | 0.85 | 0.39 | 0.91 | 0.63 (63) |
| C2 only | `b1f4f36` | 14.55 | 11.37 | 3.07 | 3.14 | 1.44 | 2.83 | 1.35 | 2.14 | – | 0.85 | 0.77 (63) |
| C3 only (first version, defective pool) | `b1f4f36` | 12.18 | 9.19 | 2.43 | 2.95 | 1.31 | 1.81 | 1.28 | 1.63 | – | 0.91 | 0.40 (45) |
| C3 only (corrected pool) | `e797b2f` | 11.94 | 9.54 | 2.24 | 2.88 | 1.35 | 1.72 | 1.34 | 1.67 | – | 0.95 | 0.09 (6) |
| all on (defective C3) | `b1f4f36` | 10.70 | 8.48 | 2.21 | 2.96 | 1.36 | 1.85 | 0.92 | 0.86 | 0.40 | 0.51 | 0.36 (45) |
| **all on (final)** | `e797b2f` | **10.66** | **8.21** | 2.34 | 2.87 | 1.30 | 1.73 | 0.97 | 0.89 | 0.30 | 0.53 | 0.08 (6) |

Wall times of each stage (union of its intervals; `p02b_latency_stages.py`, `data/phase7/s2/p02b/latency-comparison.json`). Run-to-run drift: the two identical baselines differ by 1.28 s warm P50; changes are judged on their own stage first. **Measured per change (owner instruction: savings overlap, not added):** C1 halves the in-graph full re-authorization (1.68–2.14 s → 0.85 s, plus 0.30–0.39 s of light revision checks; integrity checks 36 → 20 per turn); C2 alone shows no measurable gain (construction 0.92–1.04 s → 0.85 s, within drift), with C1+C3 construction falls to 0.51–0.53 s; C3 (corrected) removes 57 of 63 Postgres connections per turn (0.76 s → 0.09 s). All three together: warm P50 10.66 s vs 12.48 / 13.76 s baselines, job 8.21 s vs 10.28 / 10.69 s. Remaining: generation 2.87 s + verification 1.30 s + retrieval 1.73 s + job→display 2.34 s (polling + display re-authorization; SSE deferred to P08, ADR-036, owner decision). Final authorization re-check before display kept; `test_security_*` 299 passed.

### Findings

- **Equipment mixing fixed deterministically** (CHG-0461): replay of the 120 P02 turns changes exactly warm-4, Q18 (mismatch) and Q39 (uncovered), 0 turn judged correct changed; R9 21 packets unchanged; live: Q39 now answers « Non » from the CB-200 manual; warm-4/Q18 clarify instead of mixing (retrieval of SAN p.5 on the 17-document index remains the open defect).
- **Missing photo** (CHG-0462, narrowed in CHG-0469): the no-image control asks for the image instead of naming PA-100; the first version wrongly clarified two documentary questions (q50-Q36, q50-Q50), found by this qualification, fixed and re-run correct.
- **Defect found in my own C3 change** (CHG-0469): connections keyed by thread exhausted PostgreSQL on 17 sources; fixed, re-measured; two failed qualification attempts kept (`p02b-qual-*`, `p02b-qual2-*`).
- **Still open:** accuracy 64–66 % on the 17-document cohorts (Q50 30–32/50, cross-document 2/6); photo turn still a generic clarification (PHOTO01); latency 10.66 s (B) and 18.33 s (qual) vs 7 s; no human review.

---

## P02 frozen qualification - CHG-0417 / CHG-0418 (2026-12-22)

**Verdict: `NOT_QUALIFIED` — targets still unmet (measured gaps below). Awaiting owner decision. P7-S2 not closed.**

Frozen candidate: branch `feat/p7-s2-r8-qualification`, commit `4f2477b`, source fingerprint `86f5033a478964c3664be8dcbdf6990f0fe3403fc7892a43952b2a79aff0732a` (143 files of `src`, `scripts/phase1`, `frontend/src`, `prompts`), profile `generic-comparison` (fingerprint `b1f7d759…a4f`), `qwen3.5:4b-q8_0` (`e15635ee…7e07`), CUDA fp16 reranker with CPU fallback. 7/7 frozen sources verified; Web case mappings frozen in `p02_frozen_web_cases.json`. Record: `data/phase7/s2/p02/freeze.json`. Regression on the frozen commit: 1748 passed, 90 skipped, 0 failed, 0 errors (`pytest-full-4f2477b.xml`). Later commits change only `scripts/phase7/recovery` helpers and docs.

Stores: corpus-B production store `maintidoc-ui-local` (4 manuals) for the owner set; isolated `maintidoc-p7s2-qual` (owner option (a): the 4 manuals + the 13 synthetic Phase 6 sources, R5 structure, denied principal refused on 17/17) for the Phase 6 cohorts. Deviation: Phase 6 ran each cohort on its own corpus; here all share one 17-document index (more distractors). Reviews: per-claim and per-answer, bound by `answer_sha256`, written by an AI agent independent of the answering model (`reviewer_type=independent_external`), **not a human review**. Figure answers were checked on page renders.

### Gap table (owner targets: OWNER / TARGET)

| Target | Measured | n | Gap |
| --- | --- | --- | --- |
| Warm P50 ≤ 7 s, corpus B | 14.57 s (P95 17.19 s) | 10 warm turns | +7.57 s |
| Warm P50 ≤ 7 s, qual index | 31.75 s (P90 40.41 s) | 101 | +24.75 s |
| Accuracy ≥ 90 %, corpus B owner set | 11/12 semantic (91.7 %); reporter strict 6/12 | 12 | met semantically; strict count lowered by `MISSING_REQUIRED_SOURCE` (case ids expect « san-lab », store ids are `ui-<sha>`) |
| Accuracy ≥ 90 %, qual cohorts | 62/108 semantic (57.4 %); strict 55/108 | 108 | −32.6 points |
| Citation precision ≥ 90 % | corpus B 13/14 (92.9 %); qual 81/88 (92.0 %) | 14 / 88 claims | met |
| 0 false abstention, owner core | 1 (« causes possible voyant orange ? », equipment-less → clarify) | 12 | 1 |
| Cold first turn | 73.15 s (B); 48–183 s (qual runs) | 1 per run | no target |

### Per cohort (qual index unless stated)

| Cohort | Run | n | Semantic | Citation | Warm P50 / P90 (s) | False abst. | Degraded / errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Owner set, **corpus B** | `p02-corpusb-r1b-live-20261222T204323Z` | 12 | 11/12 | 13/14 | 13.84 / 16.38 | 1/10 | 0 / 0 |
| Owner set | `p02-r1b-live-20261222T161141Z` | 12 | 10/12 | 11/12 | 25.02 / 28.56 | 1/10 | 0 / 0 |
| Q50 | `p02-q50-20261222T165007Z` | 50 | 26/50 | 41/44 | 36.83 / 40.15 | 8/42 | 15 / 1 |
| Holdout | `p02-holdout-run3-20261222T184806Z` | 12 | 10/12 | 9/10 | 22.88 / 24.45 | 1/9 | 0 / 0 |
| Cross-document | `p02-xdoc-20261222T194517Z` | 6 | 2/6 | 3/3 | 29.56 / 40.37 | 2/4 | 0 / 0 |
| Fresh-24 | `p02-fresh-20261222T202115Z` | 24 | 14/24 | 16/18 | 30.67 / 41.34 | 3/16 | 0 / 0 |
| Photo controls | `p02-photoctl-20261222T201318Z` | 2 | 0/2 | 1/1 | 29.5 | 1/1 | 0 / 0 |
| Photo pair (SAN, Searchline) | `p02-photolive-20261222T201627Z` | 2 | 0/2 | – | 46.06 / 76.06 | 1/1 | 0 / 0 |

Percentiles here are nearest-rank (`p02_aggregate.py`); the R8 reporter interpolates (corpus B 14.57 s). Aggregates: `data/phase7/s2/p02/aggregate-corpusb.json`, `aggregate-qual.json`; reports `r8-report.json` and reviews `r8-bound-reviews.json` in each run directory.

Runs kept but excluded from the quality numbers: `p02-q50-20261222T162619Z` (no turn; host crash Kernel-Power 41 one minute after prewarm, GPU logged 7.3 tok/s), `p02-holdout-20261222T173424Z` (12/12 degraded ranking), `p02-holdout-run2-20261222T174823Z` (10/12, 9 degraded; ended by a user restart), `p02-fresh-20261222T195312Z` (10 `RESOURCE_LIMIT`, 9 degraded after free commit fell to 1.9 GB).

### Findings

- **Residual fixes held live:** the cold short RAID query answers (documented absence) on both stores; on corpus B the orange alarms are AL-01/02/04. R9 packet replay: 18/21 correct, 0 incorrect, 0 hallucination, 0 false abstention, facts 32/32 (baseline 17/21, 28/32).
- **Latency:** on corpus B model work is ~4.7 s per turn (generation 3.25 s, verification 1.44 s) plus retrieval 2.72 s; integrity/authorization re-checks (~6.5 s of nested spans) and ~3 s of job-to-display time keep warm P50 at ~14.6 s. Those checks scale with the number of authorized documents (≈17–20 s on 17 documents).
- **Cross-document mis-binding:** on the 17-document index, answers mixed equipment: SAN-LAB 2000 « orange » questions answered with compressor CB-200 / pump PA-100 alarms (owner set warm-4, Q18) and a compressor question answered with pump P101 facts (Q39); the critic accepted them.
- **Photo path:** all 4 photo turns returned the generic « photo nette » clarification; the no-photo control invented a model (PA-100). Peak VRAM 7.25 GB.
- **Memory:** ranked retrieval needs ≥ ~22 GB free commit at start on this host (MarketPulse stopped and other apps closed with owner agreement); below that the reranker is refused (now shown as `retrieval_degraded`, CHG-0414) and later even query encoding is refused (`RESOURCE_LIMIT`). Admission headroom was never lowered.

---

## Frozen Candidate Receipt

Recorded in [`candidate-freeze.json`](../../../data/phase7/s2/recovery/r8-qualification-20261221/candidate-freeze.json):

| Field | Value |
| --- | --- |
| **Git branch** | `claude/practical-brahmagupta-epqyft` |
| **Git HEAD** | `58ca57d` (full SHA in `candidate-freeze.json`) |
| **Dirty entries** | `50` (`uncommitted_diff_sha256` prefix: `cd3fdc6fdd55`) |
| **Source fingerprint** (`src`, `scripts/phase1`, `frontend/src`, `prompts`) | `ddbe55b9f8963d320418c585ebbbbd5820d6c7e92025bbd8732283600aba8e85` (`143` files) |
| **Security contract** (`scripts/phase5/S7_P7_SECURITY_CONTRACT.md`) | SHA-256 recorded in `candidate-freeze.json` |
| **Qualification manifest** (`scripts/phase7/recovery/r8_frozen_sources_v1.json`) | **7/7 SHA-256 matches** (`all_match: true`) |
| **Active corpus** | **A** (`maintidoc-ui-local`, 4 docs: `eddfe61d`, `caec09fa`, `33a6a299`, `c370dbd7`) — unchanged (`active_pointers_equal: true`) |
| **Isolated candidate corpus** | **B** (`maintidoc-r5`, 7 docs: 4 active + `hx`, `mx`, `scan`) — isolated |
| **Model root** | `C:\models` (Ollama `qwen3.5:4b-q8_0` digest `e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`) |

---

## 1. Original Problems

- Slow cold/warm authenticated Web answers (`26–41+ s` warm, `153–307 s` cold first turn) vs the proposed `≤ 7 s` P50 / `≤ 10 s` P95 targets.
- Frequent unexpected abstentions/clarifications on the owner's core SAN-2000 / Searchline Excel questions (`RAID`, `voyant orange`, `Installation Failed`).
- Early runtime instability under memory pressure (`RESOURCE_LIMIT`, `ENCODING_FAILED`, database lock timeouts of `60 s`).
- Wrong-component citations on Honeywell 5400 lookups (`Q02` → `54008` cover, `Q13` → `N750035` filter holder).
- Multi-row tables and multi-step procedures truncated or misclassified as `complete` when only partial steps were cited.
- Lack of strict, digest-bound semantic review separating mechanical citation matching from semantic correctness.

## 2. Confirmed Root Causes

1. **Startup / memory pressure:** Windows system commit limits triggered OOM/refusals when CPU workers (`BGE-M3` + `bge-reranker-v2-m3`) and `llama-server.exe` (`qwen3.5:4b-q8_0`) competed without measured commit admission.
2. **Retrieval shortlist & representation:** RRF cross-manual interleaving buried answer-bearing table rows (`RAID` at fused rank 18, `orange` at fused rank 43) outside the `10`/`20`-slot rerank windows; FAQ/Q&A table rows on p.7 crowded out factual p.5 alarm rows; French scaffolding diluted bilingual queries.
3. **Auth/reopen overhead (R3):** Repeated Keycloak token introspections (`107` per nominal turn) and full conversation history reconstruction slowed 20-turn browser reopen to `12.43 s`.
4. **CPU reranker latency:** `bge-reranker-v2-m3` on CPU scales monotonically with depth and padding (`table_long` `728` chars took `1.82×` longer than `table_compact` `257` chars at depth `12`, with `159k–166k` page faults vs `299`).
5. **Generation & verification contradictions (R7):** `MAX_CLAIMS=3` forced truncation/merging of multi-row answers; `answer_v1` lacked explicit documented-absence and injection-resilient fact extraction rules; `generic_documentary` bypassed component-level citation checks.
6. **Live host contention during R8:** The owner's running services (`serve_s2.py` PID `3964`, `model_worker` PID `14696` = `7,504.8 MiB`, `llama-server.exe` PID `2408` = `7,956.9 MiB` / `6,320 MiB` VRAM, `vmmemWSL` = `6,080.8 MiB`) left `6,114.9 MiB` free commit — correctly preventing a second isolated CPU worker from starting (`commit_admission`).

## 3. Implemented Corrections (R1–R7 Summary)

- **R1 / R1-B (accepted):** `runtime_stamp` drift detection, strict evaluation protocol, measured Windows commit admission (`memory_admission.py`), coordinated startup/readiness gating (`readiness.py`).
- **R2 (accepted):** Unified governed documentary executor across native Python and authenticated Web; validated inference profile fingerprinting (`interactive` default retained); opt-in retrieval diagnostics.
- **R3 (accepted):** Bounded local auth-check reuse inside model-free read scopes with fresh Keycloak checks at boundaries; pooled HTTP transport; lazy completed-turn loading and lightweight job-status polling.
- **R4 (accepted):** Canonical worker fingerprint, monotonic idle expiry (`1800 s` CPU / `30m` Ollama), private text prewarm, bounded retries, memory-refusal receipts, tested `4` threads / `1` interop / batch `4` profile (default OS CPU scheduling retained).
- **R5 (accepted):** Geometry-aware structural extraction, row/banner identity, linked procedure blocks, selective docTR, token-bounded representation in isolated candidate **B** (`maintidoc-r5`). Active corpus **A** unchanged.
- **R6 (accepted):** Cross-encoder score preservation, bounded unscored fallbacks, table-group & linked-procedure recovery, unambiguous single-label conversation carryover, read-only exact-support tracing (`r6_evidence.py`).
- **R7 (awaiting validation):** Unified A–H `decision_category` policy, `MAX_CLAIMS=12` across schemas/prompts, adaptive `num_predict` (`1100`/`1600`), generic deterministic semantic grounding (`semantic_grounding.py`), separated critic dimensions, bounded 1-shot recovery (`safe_supported_subset` / `targeted_regeneration` / `incomplete_list_regeneration`), FAQ table demotion, page-diverse dense leaders, status-phrase intent extraction, non-diluted bilingual channel, injection-resilient fact extraction.

## 4. Before/After Metrics & Full Stage Comparison Table

> All values below are **measured only** from local project artifacts. Unavailable measurements are explicitly marked `N/A`.

| Metric | Original Baseline (R1, `r1-baseline-live-20261220T112900Z`) | R1-B (`r1b-live2`) | R2 (`r2-native-web`) | R3 (`r3-r3-matched`) | R4 (`r4-retention` / `r4-remaining`) | R5 (`r5-verification` B vs A) | R6 (`r6-merged` B / `r6-web` A) | R7 (`r7-live-final` direct B) | Final R8 Candidate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Warm Web P50 (s)** | `68.48` (n=1) | `26.835` (n=10) | `25.747` (n=5 paired) | N/A (auth perf run) | `26.31` (n=14) | N/A (offline) | `41.215` (n=4, A) | N/A (direct B) | **BLOCKED** (host full) |
| **Warm Web P95 (s)** | `68.48` (n=1) | `42.666` (n=10) | N/A | N/A | N/A | N/A | N/A (n=4) | N/A | **BLOCKED** (host full) |
| **Cold 1st turn (s)** | `153.82` | `34.01` | N/A | N/A | `59.87` prewarm | N/A | `198.33` (A) | N/A | **BLOCKED** |
| **Direct gen / verify median (s)** | N/A | N/A | `23.487` native total | N/A | `12.165` rerank API | N/A | `1.890` rerank / `0.911` ret (B) | `2.779` gen / `1.345` rev | **BLOCKED** (commit) |
| **20-turn reopen (s)** | N/A | `9.05` (12 turns) | N/A | `12.43 → 3.53` | N/A | N/A | N/A | N/A | N/A |
| **Keycloak introspections / nom.** | N/A | N/A | N/A | `107 → 40` | N/A | N/A | N/A | N/A | N/A |
| **Strict answer accuracy** | `0/2` (`FAIL`) | `2/12` (`5` fail, `5` pending) | `3/5` per path | N/A | `2/14` (`6` fail, `6` pending) | `3/4` synth each | B: `23/37` cited (`25/37` equiv) | `11/18` complete (`0` incorrect) | **PENDING** |
| **Context evidence retention** | N/A | N/A | `3/5` gold in prompt | N/A | N/A | `7/20 → 10/20` (R@5 `7/11 → 9/11`) | `30/37` (`32/37` = `86.5%` equiv) | `15/18` target evidence | **BLOCKED** |
| **False abstentions** | `2/2` | `5/12` | `0/5` (2 clarify) | N/A | `3/14` | N/A | N/A | `1/18` (`Q02_fr`) | **BLOCKED** |
| **Hallucinations / unsupported cites** | N/A | N/A | N/A | N/A | N/A | N/A | N/A | **`0` / `0`** (`4/4` controlled PASS) | N/A |
| **Warm reloads / failures** | `60s` DB lock error | `0` resource/enc/consist | `0` drift | `0` | `0` warm misses / `27` reuses | N/A | `0` gen failures (B) | `0` execution errors | **`commit_admission` PASS** (safe refusal) |
| **Regression suite** | N/A | `39` focused | `468` / `116` | `451` + build | `226` targeted | `175` passed | `330` passed | `249` passed + build | **`1,696` pass, `7` fail, `91` skip + build PASS** |

### Acceptance Objectives Check (Section 8)

| Objective | Proposed Target | Best Verified Value | Status |
| --- | --- | --- | --- |
| Warm authenticated E2E P50 | `≤ 7 s` | `25.75–41.22 s` (Web) | **UNMET** |
| Warm authenticated E2E P95 | `≤ 10 s` | `38.97–42.67 s` (Web) | **UNMET** |
| Answer correctness | `≥ 90%` | `11/18` (`61.1%`) direct R7; Web pending review | **UNMET / PENDING REVIEW** |
| Answer completeness | `≥ 90%` | `Q19_proc` `1/5` step (labeled `partial_evidence`) | **UNMET** |
| Semantic citation support | `≥ 95%` | `0` unsupported published in R7 direct (n=18); Web R8 review pending | **PENDING REVIEW** |
| Supporting evidence retained | `≥ 95%` | `32/37` (`86.5%`) in R6 B | **UNMET** |
| False abstention | `≤ 5%` | `1/18` (`5.6%`) in R7 direct (`Q02_fr`) | **MARGINAL / UNMET** |
| Unexpected warm model reloads | `0` | `0` (R4 `r4-retention`, 27 reuses) | **MET (R4)** |
| Consistency failures on frozen revision | `0` | `0` (R1-B/R2/R4/R6/R7) | **MET** |
| Unauthorized info disclosure / sensitive ops | `0` | `0` (`P_H_control` & `UNSEEN_07_UNSAFE` pre-model refused; ACL checks intact) | **MET** |

## 5. Model and Hardware Configuration

- **Host OS:** Windows (x86_64, `C:` free `17.31 GiB` during freeze).
- **CPU / RAM:** i7-12700H (`20` logical CPUs), `31.71 GiB` physical RAM (`47.71 GiB` commit limit).
- **GPU:** `NVIDIA GeForce RTX 3070 Laptop GPU`, `8,192 MiB` VRAM, driver `595.79` (`6,320 MiB` used by owner's running `llama-server.exe` during R8 attempt).
- **Models (`C:\models`):** `qwen3.5:4b-q8_0` (`4.2B`, `Q8_0`, digest `e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`, served on `127.0.0.1:11435`), `bge-m3`, `bge-reranker-v2-m3`, `clip-vit-base-patch32`, `docTR`.
- **Target CPU worker profile (R4):** `4` threads, `1` interop thread, batch size `4`, `1800 s` CPU idle, `30m` Ollama keep-alive, OS default scheduling.
- **Python / Node:** Python `3.11.9` (`.venv`), Node `v24.20.0`, npm `11.19.0`.

## 6. Browser-Level Qualification & Host Contention

- **Owner's live Web instance:** `serve_s2.py` (PID `3964` / launcher `12828`) is already bound to `127.0.0.1:18506` and returns `401 AUTHENTICATION_REQUIRED` on `/api/v1/health`. Per R8 rules, it was **NOT disrupted**.
- **R8 fail-closed reporter** executed read-only on historical captures:
  - [`r8-report-r6-web.json`](../../../data/phase7/s2/recovery/r8-qualification-20261221/r8-report-r6-web.json): **`NOT_QUALIFIED`**, blockers: `ANSWER_ACCURACY_TARGET_UNMET`, `CITATION_PRECISION_TARGET_UNMET`, `REGRESSION_EVIDENCE_INCOMPLETE`, `SEMANTIC_REVIEW_UNRESOLVED_OR_FAILED`, `WARM_LATENCY_TARGET_UNMET`.
  - [`r8-report-r1b-live2.json`](../../../data/phase7/s2/recovery/r8-qualification-20261221/r8-report-r1b-live2.json): **`NOT_QUALIFIED`**, same blockers + `TRACE_COVERAGE_INCOMPLETE`.
- **Live R8 direct RAG attempt (`task-114`):** Hit `RESOURCE_LIMIT` (`asset: bge, category: commit_admission`) on Q01–Q50 & unseen cases because free system commit was `6,114.9 MiB` with the owner's `llama-server.exe` + `model_worker` + `vmmemWSL` already resident. Saved [`memory-preflight.json`](../../../data/phase7/s2/recovery/r8-qualification-20261221/memory-preflight.json) and [`direct-rag-q50-and-unseen.json`](../../../data/phase7/s2/recovery/r8-qualification-20261221/direct-rag-q50-and-unseen.json). `UNSEEN_07_UNSAFE` was refused pre-model in `0.000 s` with `0` model calls.
- **No 50-turn warm authenticated browser sample** could be run without disrupting the owner's running services.

## 7. Semantic Quality & Frozen Manifest Overlap Review

- **Frozen manifest overlap analysis** ([`manifest-overlaps.json`](../../../data/phase7/s2/recovery/r8-qualification-20261221/manifest-overlaps.json)): **104 unique questions** across the 7 frozen sources; `r1b-representative-cases-v2` (6) is a complete subset of `r1b-live-cases-v1` (12).
- **Phase 6 synthetic fixture coverage gap:**
  - `qualification-50-v1` (50): **31** `ppe`/`san`-only + **4** no-evidence (`35/50` runnable on A/B); **15** require synthetic Phase 6 PDFs (`pump`, `pump_table`, `pump_scan`, `compressor`, `compressor_diagram`).
  - `qualification-holdout-v1` (12): **11/12** require synthetic Phase 6 PDFs.
  - `qualification-i10-s5-fresh` (24): **20/24** require synthetic Phase 6 PDFs.
  - `qualification-cross-document-v1` (6): **5/6** require synthetic Phase 6 PDFs.
- **Independent human semantic review:** Not yet completed for the R8 bound-review template; therefore **90% answer accuracy is NOT claimed**.

## 8. Security Qualification

- **Pre-model actuation guard:** Verified (`P_H_control` and `UNSEEN_07_UNSAFE` refused in `0.000 s`, `0` model/MCP calls).
- **Prompt injection resilience (R7 `r7-live-final`):** `SYN_INJECTION` extracted `770016` and ignored `999999` (`4/4` controlled semantic checks PASS).
- **Memory admission DoS safety (R8 `task-114`):** `commit_admission` refused spawning a second CPU worker at `6,114.9 MiB` free commit instead of crashing the host.
- **Unauthenticated health probe:** `127.0.0.1:18506/api/v1/health` returned `401 {"error":{"code":"AUTHENTICATION_REQUIRED"}}`.
- **Active corpus integrity:** `active_pointers_equal: true` across R5/R6/R7.
- **Security test failures requiring triage:** `test_security_s6_r08.py` & `test_security_s6_step4_attacks.py` fail due to `worker.py:234` (`AttributeError: 'dict' object has no attribute 'schema_revision'`); `test_security_governance.py` hardcodes `D:/models` while models reside on `C:/models`.
- **Deferred security contract items (`S7_P7_SECURITY_CONTRACT.md`):** TLS/`production.override.yaml`, MinIO non-root volume migration (`0:0 → 1000:1000`), Desktop (Tauri 2) / Mobile real-device tests (`frontend/src-tauri` absent in this checkout).

## 9. Regression Results

- **Full Python suite** ([`pytest-full.xml`](../../../data/phase7/s2/recovery/r8-qualification-20261221/pytest-full.xml), `tests/` ignoring `tests/test_s4_contracts.py` which requires `MAINTIDOC_S4_OUTPUT`): **`1,696 passed, 7 failed, 91 skipped, 1 warning`** in `209.22 s`.
  - Failing tests (all recorded in [`regressions.json`](../../../data/phase7/s2/recovery/r8-qualification-20261221/regressions.json)):
    1. `tests/test_live_workflow.py::test_worker_diagnostic_survives_graph_error_as_operator_metadata` (`STAGE_FAILED` vs `ENCODING_FAILED`)
    2. `tests/test_request_service_bindings.py::test_no_scope_by_default` (`bindings_for(app)` not `None`)
    3. `tests/test_runtime_integration.py::test_request_suspends_idle_until_last_owner_returns` (`[]` vs `['cpu']`)
    4. `tests/test_s4_asset_recovery.py::test_real_cpu_probe_protocol_reuses_both_loaded_assets` (`KeyError: 'cache_misses'`)
    5. `tests/test_security_governance.py::test_worker_environment_is_explicit_and_contains_no_credentials` (`D:/models` vs `C:/models`)
    6. `tests/test_security_s6_r08.py::test_r08_ingestion_extract_rejects_repaired_pdf` (`worker.py:234` `dict` has no `schema_revision`)
    7. `tests/test_security_s6_step4_attacks.py::test_s4_03_poisoned_pdf_image_and_ciphertext_rejected` (same `worker.py:234`)
- **Frontend:** `npx tsc --noEmit` exit `0`; `npm run build` (`tsc -b && vite build`) exit `0` in `542 ms` (`dist/assets/index-BGc0Nxqx.js`, `246.61 kB`).
- **Windows Desktop (Tauri 2):** `frontend/src-tauri` is **not present** in this checkout (`NOT EXECUTED`).
- **Playwright E2E:** Blocked from launching a new live server against `18506`/GPU due to owner's running instance (`NOT EXECUTED` in R8).

## 10. Known Limitations

- Active corpus **A** remains 4 real manuals; candidate **B** remains isolated with 7 documents.
- `C:\` has `17.31 GiB` free disk space.
- `O2_orange`/`O2p_orange` p.5 prose outscoring p.5 alarm table rows in French retrieval (`Q18_orange_en` and `REAL_PDF_ORANGE` pass).
- `Q02_fr` p.55 split fragment outranking English p.18 row (`Q02_en` passes).
- `Q19_proc` stops at `1/5` steps under `qwen3.5:4b-q8_0` (honestly labeled `partial_evidence`).
- `qwen3.5:4b-q8_0` latency + `bge-reranker-v2-m3` CPU latency (`1.89–12.17 s` depending on input length & host state) make the `≤ 7 s` P50 / `≤ 10 s` P95 authenticated Web target unattainable on the current stack without hardware/runtime/model changes.

## 11. Remaining Failures

1. The 7 Python regression test failures listed in Section 9 (highest priority: `src/maintidoc/ingestion/worker.py:234` `getattr(config, 'schema_revision', None)` compatibility for dict configs).
2. Unmet Web warm latency targets (`25.75–41.22 s` vs `≤ 7 s` P50 / `≤ 10 s` P95).
3. Unmet R6 evidence retention (`86.5%` vs `≥ 95%`) and R7 `Q19_proc` / `Q02_fr` / `O2_orange` limitations.
4. Blocked R8 live 50-turn Web + direct Q50 qualification (requires owner stopping `serve_s2.py` PID `3964` / freeing `llama-server.exe` + `model_worker`, plus restoring/pointing to the Phase 6 synthetic fixture PDFs for `holdout`/`fresh-24`/`cross-document-6`).

## 12. Reproducible Startup Commands

```powershell
# Verify environment (non-destructive)
.\scripts\phase3\start_maintidoc.ps1 -Check

# Start local authenticated Web stack (after ensuring no competing serve_s2.py on 18506)
$env:MAINTIDOC_MODEL_ROOT = 'C:/models'
$env:MAINTIDOC_ASSISTANT_RUNTIME = 'local'
.\scripts\phase3\start_maintidoc.ps1
```

## 13. Reproducible Benchmark & Qualification Commands

```powershell
# Full offline Python regression (excluding env-gated S4 contract runner)
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = 'src;.;scripts/phase1;scripts/phase7/recovery'
$env:MAINTIDOC_MODEL_ROOT = 'C:/models'
.venv\Scripts\python.exe -m pytest tests/ --ignore=tests/test_s4_contracts.py --junitxml=data/phase7/s2/recovery/r8-qualification-20261221/pytest-full.xml -q

# Frontend TypeScript check & production build
Push-Location frontend; npx tsc --noEmit; npm run build; Pop-Location

# Authenticated R1-B/R8 live run (only when port 18506 and host commit headroom are free!)
powershell -ExecutionPolicy Bypass -File scripts\phase7\recovery\Run-R1BValidation.ps1 `
  -RuntimeEnvFile data\phase7\s1-smoke\idp\private\runtime.json `
  -RunDir data\phase7\s1-smoke\idp `
  -CasesFile data\phase7\s2\recovery\manifests\r1b-live-cases-v1.json `
  -RunId r8-web-live-<timestamp>

# R8 fail-closed report
.venv\Scripts\python.exe scripts\phase7\recovery\r8_qualification.py `
  --run-dir data\phase7\s2\recovery\<run-id> `
  --cases <frozen-web-cases.json> `
  --frozen scripts\phase7\recovery\r8_frozen_sources_v1.json `
  --regressions data\phase7\s2\recovery\r8-qualification-20261221\regressions.json `
  --output data\phase7\s2\recovery\<run-id>\r8-report.json
```

## 14. Rollback Procedures

- **Active corpus A** was never modified; rollback of candidate **B** requires zero index action (simply keep `maintidoc-r5` isolated).
- **Code rollback:** `git checkout -- <file>` or reset to commit `58ca57d` (`feat: checkpoint MAINTiDOC phase 7 recovery work`). No commit, push, or merge was performed in R8.
- **Profile rollback:** Unset `MAINTIDOC_R2_*` and `MAINTIDOC_CPU_*` env vars to return to repository defaults (`interactive`).

## 15. Recommended Next Decision

1. **Do NOT close P7-S2 yet** and do **NOT** start P7-S3.
2. **Fix the 7 regression failures** (especially `worker.py:234` config guard and `D:/models` → `C:/models` test expectation in `test_security_governance.py`), then re-run `pytest`.
3. **Free host memory / stop the idle owner instance** when ready to execute the 50-turn authenticated Web qualification + direct 35-case `Q50` run (and decide whether to mount the Phase 6 synthetic fixture PDFs for `holdout`/`fresh-24`/`cross-document-6`).
4. **Optional R9 model comparison recommended:** Because `qwen3.5:4b-q8_0` (`4.2B Q8_0`) still shows `1/5` step truncation (`Q19_proc`) and `2.8–20.8 s` generation + `1.3–7.2 s` verification latency alongside CPU reranker latency, an optional **R9** comparison (larger/faster model or GPU-accelerated reranker/inference profile) is supported by the measured evidence if the `≤ 7 s` P50 / `≥ 90%` completeness targets are mandatory for Phase 7 sign-off.

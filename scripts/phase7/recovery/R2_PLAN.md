# MAINTiDOC — R2 execution plan (PROPOSED — not started)

**Status:** PROPOSED, awaiting explicit owner approval. R2 must not start before that approval (owner gate).
**Prerequisite:** R1-B owner validation (`R1B_STABILIZATION.md` §12).
**Branch:** `feat/p7-s2-latency-quality`. No model replacement or fine-tuning (reranker adaptation is Phase 6,
original reranker retained). No document-specific answers, page numbers or entity names in runtime code.
**P7-S2 acceptance objectives (unchanged):** ≥ 90 % accuracy on the qualified set, 10 s latency target.

## 0. Evidence baseline

* R1-B runs 1–3: `r1b-live-20261220T121545Z`, `r1b-live2-20261220T130020Z`, `r1b-live3-*` (12 cases each).
* Independent quality review: `data/phase7/s2/recovery/r1b-quality-review-20261220/` — 7 PASS / 5 FAIL per run;
  every FAIL is an `UNEXPECTED_ABSTENTION` on the RAID or orange-light questions.
* Warm latency decomposition (run 2, traced turns, backend wall 21–23 s, browser 25–28 s):
  CPU worker reply 7.4–12.9 s (reranker inference; BGE encode 0.25 s), Qwen 4.7–8.2 s over 2 calls
  (generation + evidence check), service construction 1.2 s, authentication/introspection ~1.5 s
  (5 s window experiment), integrity/reauthorization ~1.6 s, browser polling/display ~4–5 s.

## 1. Root-cause analysis to confirm first (diagnostic only, no fix yet)

| ID | Failure | Observed evidence | Hypothesis to confirm |
| --- | --- | --- | --- |
| RC1 | owner-raid → `CITATION_REJECTED` | generation correct (p.2 table row), critique `supported=[false]` | evidence-check false negative on table-row text (unaccented / pipe-separated) vs accented statement |
| RC2 | reformulated RAID, warm orange → clarify | 5/5 context slots = short identity fragments (titles, « Equipment ID … ») | entity-only chunks win fusion/rerank; no minimum informativeness in context selection |
| RC3 | orange (first wording) → clarify | p.5 pedagogical paragraph retrieved, alarm-table rows absent | table rows not retrievable as units / not grouped with their header; in-document meta-instruction (« MaintiDoc doit demander le code ») treated as instruction |
| RC4 | RAID p.4 sentence never retrieved | « Aucun type de protection RAID n'est prescrit » absent from every context | lexical/semantic mismatch « niveau de RAID » vs « type de protection RAID » + ranking depth |

Per RC: replay the stored query through retrieval only (no generation), dump candidate pools, fusion ranks,
rerank scores, context choices and critique inputs; record in `data/phase7/s2/recovery/r2-*/rca/`.

## 2. Work packages (each generic, measured against fixtures, never keyed to a document)

1. **Context assembly (RC2, RC3):** penalize or merge chunks below an informativeness threshold
   (token count / distinct content terms, computed generically); keep at most one identity/title fragment;
   restore table header + matching rows as one citable group (generalize the existing bounded header/row
   restoration); measure slot usage on all cases.
2. **Retrieval & ranking (RC2, RC4):** inspect BM25/dense fusion weights and candidate depth for short questions;
   query expansion only from generic linguistic rules (no domain synonyms tied to a document); verify table-row
   chunks exist in the index (ingestion audit, read-only).
3. **Evidence verification (RC1):** compare the critic decision with deterministic quote/entailment checks;
   normalize accents/table separators before the critic sees text; log critic disagreements; keep refusal on
   genuine contradictions. Same VLM (no model change).
4. **Abstention policy (RC3):** treat in-document instructions addressed to the assistant as data (prompt rule
   exists; verify it reaches the evidence-check prompt too); when retrieved rows list documented possibilities,
   answer with them (Lot 6 rule) — measure unexpected abstentions on all cases, not only the two failing ones.
5. **Citation accuracy:** extend `eval_protocol.py` checks (cited page within required pages, quote ⊂ evidence,
   statement entailed); add a citation-precision metric per run.
6. **Latency (toward 10 s):** profile per stage with complete traces (runner caps fixed); candidates, each
   measured before adoption: reranker pool size/depth and pair length on CPU (largest share, 7–13 s); single
   Qwen call or shorter verification prompt; reuse of constructed services across turns (1.2 s);
   authentication cost (R3 scope — only measured here); push/long-poll instead of polling (4–5 s); integrity
   re-reads caching within one request. Keep memory admission and readiness gates unchanged.

## 3. Regression and generalization protocol

* Fixed sets: R1-B 12 live cases + the 50-case P6 replay + the isolated holdout `qualification-holdout-v1`
  (`tune_allowed: false`, never used for tuning).
* **Unseen questions:** before any tuning, freeze a new set of reformulations and new questions on existing
  documents (including other manuals in the corpus), written and stored in evaluation data only; used only for
  final measurement.
* Every change: targeted tests, full `tests/` suite (known infrastructure suites excluded and reported), live
  authenticated run with `Run-R1BValidation.ps1`, trace coverage 12/12, independent review of new answers.
* Report quality (PASS / FAIL / pending review), unexpected abstentions, citation precision, latency p50/p95 by
  phase (cold, warming, warm, idle), memory headroom — compared with R1 and R1-B.

## 4. Gates

1. Owner approves this plan → R2 diagnostic (§1) only.
2. RCA report reviewed → owner approves selected work packages.
3. Each work package: evidence + regression → owner review. No P7-S2 closure, no P7-S3, no merge.

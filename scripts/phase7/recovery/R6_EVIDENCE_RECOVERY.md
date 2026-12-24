# R6 documentary evidence recovery

**Scope.** The owner authorized R6 after accepting R5 with documented limitations. The R6 latency and evidence-retention objectives are local targets. Documentary provenance, current authorization and exact citations remain mandatory under the project specification §2, pp. 1–2. Ranking and context changes are reversible engineering hypotheses. The serving corpus remains A. The offline comparison reads the seven frozen R5 B bindings.

## Implementation

- The generic comparison profile retains the shared BGE-M3 query encoding and exact Qdrant cosine search. Authorized per-index BM25 branches use the original query, normalized terms and bounded bilingual and exact-identifier variants. Cross-manual RRF combines channel ranks and verified passage coverage. Equipment identifiers can favor a uniquely matching manual. Explicit comparison can reserve a place for another authorized source.
- The cross-encoder takes one bounded, length-grouped batch after coarse ranking. Each returned finite score follows its candidate ID. Duplicate representations share inference only inside the scored prefix. Locally traced stages distinguish the shortlist, actual reranker text, scored output, unscored tail, fallback and structural additions.
- Direct questions start from compact seeds. Unscored alternatives need an explicit identifier or visual reason to displace a scored seed. The existing five-text-passage and image limits remain in force. Verified table groups retain the header and matching rows. Numbered procedures can read a bounded linked sequence with a prerequisite and a broken-line continuation. Packets preserve document boundaries, source order for procedures, and contiguous excerpts for exact quotes.
- Conversation context carries one explicit model label from the immediately preceding reauthorized successful turn. Independent short questions, new model identifiers, ambiguous histories, troubleshooting and failed or abstained turns receive no carryover. Previous claims, values and question prose stay out of retrieval and documentary evidence.
- The opt-in local diagnostics join passage identities across the authenticated retrieval trace, actual generator input and verified quote. They record identities and content digests. Source-page and extracted/indexed support are evaluated independently against the authorized source in the R6 read-only harness.

## Evidence and known limits

The two web runs and the R5 B comparison exercise different generations and admission paths. Keep their latency and correctness results separate. R5 B is inspected through the local-owner read, with the normal generator and critic used for the optional generation stage. Authenticated measurements use the approved serving bindings and normal Keycloak session checks.

The first B run hit an unregistered observability span for seven identifier queries. Registration fixed the failure. The next B run completed 18/18 and provided a development checkpoint. The first five-turn authenticated run completed and reopened all cases, but its runtime drift flag invalidates qualification. Both attempts remain archived.

For Q02 and Q13 the canonical fixture judges the French p. 55 source. On B, the observed citations are the exact English equivalents on p. 18, bound respectively to rows 11 and 16. The canonical page metrics retain their original denominator. Q42's specific schematic is outside the accepted R5 and active A bindings. The R6 HX fixture exercises mixed-language visual selection on a rotated page and the historical Q42 qualification remains available for source-specific comparison.

For Q19, the first B run picked a different nearby procedure. The frozen run uses the matching section title to recover the four linked records on p. 3. They carry all five required checks through packing and into the actual generator request. The verified output cites only the first check. The loss is visible in the proposed answer before the critic.

The offline evaluation distinguishes hit passage presence, representation loss, packing loss and verified-quote presence. A verified quote containing expected text establishes literal support coverage. Full answer correctness also requires checking every claim, qualifier, relationship and omission against the source. The off-target document rate is a narrow noise proxy for this single-target cohort.

## Reranker depth, table length and residency

The `Q18` sweep uses the same CPU worker, pinned model, question, candidate order and bounded representation per candidate across the `6/10/12/20` prefixes. Each prefix ran twice, with reverse order on the second pass. A follow-up `table_compact` vs `table_long` sweep at depth `12` (`r6-completion-retry/rerank-depths.json`, 12 runs total) isolates the effect of long table text length and padding:

| Arm / scored prefix | Runs | Median wall time | Median inference API | Max length (chars) | Padded chars est. | Judged Q18 rows in reranked top 5 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `compact` / 6 | 2 | 1.362 s | 1.311 s | 142 | 580 | 1/3 |
| `compact` / 10 | 2 | 1.916 s | 1.872 s | 142 | 676 | 2/3 |
| `compact` / 12 | 2 | 2.675 s | 2.632 s | 219 | 1,248 | 2/3 |
| `compact` / 20 | 2 | 4.227 s | 4.177 s | 236 | 1,856 | 2/3 |
| `table_compact` / 12 | 2 | 3.192 s | 3.146 s | 257 | 1,420 | 2/3 |
| `table_long` / 12 | 2 | 5.812 s | 5.767 s | 728 | 3,304 | 2/3 |

The earlier `r6-final` depth sweep measured lower absolute wall times (`0.655 / 0.887 / 1.292 / 1.855 s` for `6/10/12/20`) on the same ordering; both runs show monotonic scaling with prefix depth. Replacing one compact candidate with a `728`-character table row at depth `12` increased median wall time by **`1.82×`** (`3.192 s → 5.812 s`), padded characters from `1,420` to `3,304`, and `inference_page_faults` from `299` to `158,973–166,082` without improving top-5 recall. Matching table expansion still recovered all three Q18 rows in the actual packet even though one missed the neural shortlist. R4's matched scheduling study measured warm medians of `0.783 s` at 4 threads / batch 4 versus `0.983 s` at 8/4, `1.047 s` at 8/2 and `0.947 s` at 8/8. Current workers already group similar pair lengths to reduce padding. No additional default change followed these measurements.

The earlier identical-input R4 resident run measured 12.818 s warm and 25.175 s after five minutes with zero reloads. Model-cache reuse alone does not account for that discrepancy. The local R6 results establish the achievable range for these bounded inputs and host samples. A single cause for the older long live runs remains unestablished. [R4 controlled scheduling and retention](R4_MODEL_RESIDENCY.md).

## Isolated B comparison (18/18 complete)

The completed R6 comparison merges the primary 16-case capture (`r6-frozen/traces.json`, including all 11 R5 questions) with the 2 remaining cases (`r6-hx-capot`, `r6-mx-bracket`) from `r6-completion-retry/traces.json` after Docker restarted (`r6-merged-summary.json`). `Q18` was re-run in `r6-completion-retry` alongside the depth/long-table sweep and produced the **exact same packet and 3 verified citations** as `r6-frozen`. Total: **18/18 complete, 37 fact judgments, 0 generation failures**, active pointers unchanged (`equal: true`). Ten generator outcomes were reused from identical text packets with a recorded digest. Alternate English rows for Q02 and Q13 are evaluated separately from the canonical French p. 55.

| Stage | Canonical facts observed | Cases with ≥ 1 fact | Complete cases |
| --- | ---: | ---: | ---: |
| Exact dense top 5 across documents | 17/37 | 14/18 | 10/18 |
| Dense top 5 within each index | 23/37 | 14/18 | 11/18 |
| BM25 top 5 within the judged document | 12/37 | 9/18 | 8/18 |
| Bilingual top 5 within the judged document | 7/37 | 6/18 | 5/18 |
| Generic fusion top 5 across documents | 14/37 | 13/18 | 9/18 |
| Packed context and actual generator input | 30/37 | 13/18 | 12/18 |
| Verified citations | 23/37 | 13/18 | 10/18 |
| Packed context including equivalent rows | 32/37 | 15/18 | 14/18 |
| Verified citations including equivalent rows | 25/37 | 15/18 | 12/18 |

The two completion cases:
- **`r6-hx-capot`** (independent HX manual, mixed FR/EN): retrieved rank `1` across dense/BM25/bilingual/identifiers/fusion/rerank, packed and cited verbatim (`first_absent: null`, `off_target_passages: 0`, `packet_len: 2`).
- **`r6-mx-bracket`** (development follow-up, MX-41): reached `rerank.output` at rank **`2`**, then was dropped at **`context_selection`** (`context.excluded_duplicate: 6`, `packet_len: 1`, `off_target_passages: 0`). This isolates a remaining deduplication/selection loss on `p1` when rank 1 displaces the action-bearing paragraph.

The 18-case combined context retains **32/37** judgments when equivalent English rows count (**86.5%** overall — still below the 95% target). Three of 60 packed passages (`5.0%`) came from a document outside the judged target. Median authorized retrieval was **`0.911 s`**, median full packet preparation **`5.242 s`**, and warm CPU reranking inference **`1.890 s`** (`1.681 s` if substituting the `r6-completion-retry` Q18 repeat). Fusion Recall@5 trails exact dense retrieval across documents (`14/37` vs `17/37`). On the 11 shared R5 questions, the local context retained 16/20 facts and all required evidence in 8/11 cases (versus 10/20 and 7/11 on historical B dense pack).

## Regression verification

`data/phase7/s2/recovery/r6-regression-clean.xml`: **330 passed, 0 failed, 0 errors, 0 skipped** (`15.808 s`). No source or test file was modified after this receipt.

## Authenticated Web on A

The frozen retry completed and reopened 5/5 turns through Keycloak. The runtime fingerprint remained stable. First request including readiness took 198.33 s. Four warm browser turns had a median of 41.215 s, range 35.13–48.01 s. This sample is too small to qualify a p95. Warm medians were 0.463 s for authorized retrieval, 2.457 s for reranker inference, 20.842 s for generation and 7.237 s for independent model verification. Each turn sent 12 reranker pairs. The generator measured 1,909–2,235 prompt tokens in the configured 4,096-token window, with 1,100 tokens reserved for generation. This supports the current character limits on these text cases.

| Case | Local source check |
| --- | --- |
| Q02 | Wrong component. The source quote associates 54008 with the housing cover. |
| Q13 | Wrong component. The cited filter holder differs from the requested connector. |
| Q18 | All three orange rows and meanings present. |
| Q19 | First two of five checks present. Later checks and the validation condition missing. |
| Q27 | All five prerequisites present with the corresponding source text. |

The local source check is bound to the browser capture digest. R8 independent semantic review and broader performance qualification remain open. [Source check](../../../data/phase7/s2/recovery/r6-authenticated-frozen/local-source-check.json) · [Web timing summary](../../../data/phase7/s2/recovery/r6-authenticated-frozen/summary.json).

## Run locally

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = 'src;.;scripts/phase1'
$env:MAINTIDOC_CPU_THREADS = '4'
$env:MAINTIDOC_CPU_INTEROP_THREADS = '1'
$env:MAINTIDOC_RERANK_BATCH_SIZE = '4'
.venv/Scripts/python.exe scripts/phase7/recovery/r6_evidence.py `
  --output data/phase7/s2/recovery/r6-review --sweep Q18 --generate
```

Use fresh output directories and the pinned offline stores/model. `--reuse-generated` and `--reuse-sha256` can reuse the earlier local generator result for an identical text packet, question and judgment. The trace identifies every reused case. Visual packets run again. The authenticated run uses the existing [R1-B validation runner](Run-R1BValidation.ps1), the [frozen five-question manifest](../../../data/phase7/s2/recovery/manifests/r6-web-cases-v1.json) and the `generic-comparison` profile. Keep tested CPU scheduling run-local. The R4 matched CPU receipt and the R6 depth sweep measure separate workloads.

**Awaiting Validation.** See [B traces](../../../data/phase7/s2/recovery/r6-frozen/traces.json), [completion retry traces](../../../data/phase7/s2/recovery/r6-completion-retry/traces.json), [merged 18-case summary](../../../data/phase7/s2/recovery/r6-merged-summary.json), [long-table & depth sweep](../../../data/phase7/s2/recovery/r6-completion-retry/rerank-depths.json), [earlier depth sweep](../../../data/phase7/s2/recovery/r6-final/rerank-depths.json), [active pointer comparison](../../../data/phase7/s2/recovery/r6-completion-retry/active-pointers.json), [regression receipt](../../../data/phase7/s2/recovery/r6-regression-clean.xml) and [authenticated capture](../../../data/phase7/s2/recovery/r6-authenticated-frozen/browser-capture.json).

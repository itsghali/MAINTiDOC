# R7 — Grounded Generation, Answer Completeness and Semantic Verification

**Status:** **R7 Awaiting Validation** (`CHG-0387` + `CHG-0388` follow-up). Active corpus remains **A** (`maintidoc-ui-local`); candidate **B** (`maintidoc-r5`) remains isolated. Model unchanged: **`qwen3.5:4b-q8_0`** (`e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`). P7-S3 not started.

## 1. Answer Pipeline Audit (Rules That Reject, Drop, Clarify, Abstain, Truncate, or Hide)

| Stage / file | Rule | Effect | R7 action |
| --- | --- | --- | --- |
| `prompts/answer_v1.yaml` | Forbade non-empty `claims` for grounded `clarify`; omitted documented absence; conservative refusal on mixed injection passages | Converted alternatives/absences into abstention; abstained instead of extracting valid facts beside an injection | Aligned with A–H policy, French over English manuals, documented absence, and injection-resilient fact extraction |
| `prompts/evidence_check_v1.yaml` | Mixed support/relevance/completeness; no explicit FR↔EN translation or documented-absence acceptance | Rejected faithful French answers and explicit absence quotes | Separated dimensions; accepted faithful FR translations & explicit documented absence; rejected wrong-component/cross-row bindings |
| `src/maintidoc/assistant/grounding.py` | `Answer.claims` `max_length=3`; `ShortText` `250`; `quote` `1000` (vs wire `450`) | Forced merging/truncation of multi-row tables & procedures | Unified `MAX_CLAIMS=12`, `MAX_STATEMENT_LEN=280`, `MAX_QUOTE_LEN=1000`, `MAX_QUOTE_SCHEMA_LEN=600`; added `decision_category()` (A–H) |
| `scripts/phase1/assistant_service.py` | `schema()` `maxItems=3`; duplicate regex-strip; `"max de 3 claims"`; `generic_documentary` bypassed `component_citation_supported()`; `GENERIC_REVIEW_SYSTEM` lacked positive documented-absence rule & documentary `outside_documentary_role` counter-example | Accepted Q02/Q13 wrong components; rejected `REAL_PDF_RAID` documented absence; false `outside_documentary_role` on `O4p_install` | Unified `MAX_CLAIMS=12`; adaptive `num_predict` (`1100` simple / `1600` structured); wired deterministic `check_answer_semantics()` before `apply_review()`; added positive documented-absence rule & split-procedure guidance |
| `src/maintidoc/assistant/calculations.py` & `issue_catalogue.py` | `Operand.claim` `le=2`; `issue_catalogue` sliced `items[:3]` | Blocked claim indices >= 3 and hid rows 4–12 | Updated to `le=11` and `items[:MAX_CLAIMS]` |
| `src/maintidoc/assistant/decision_recovery.py` | `RECONSIDER` forbade asserting an attribute is unspecified in `decision=answer` | Contradicted Owner Case 1 (documented absence) | Allowed explicit documented absence with literal quote; kept silence as `abstain` |
| `src/maintidoc/assistant/live_workflow.py` & `orchestration.py` | No targeted regeneration on deterministic semantic failure or incomplete numbered steps | Lost recoverable answers or kept unflagged partial procedures | Added 1 bounded recovery (`targeted_regeneration` / `incomplete_list_regeneration`) inside 6-call budget with telemetry |
| `src/maintidoc/assistant/generic_ranking.py`, `context.py`, `query_intent.py`, `retrieval.py` | `0.25 * best` + `section_limit=1` dropped same-page rare-term specs (`O1_raid`); p.7 FAQ/Q&A table rows crowded out p.5 factual table (`O2_orange`); embedded status phrases (`Installation Failed`) lacked anchor (`O4p_install`); `bilingual` diluted by French scaffolding | Upstream retrieval losses hiding exact evidence from generation | Added complementary same-page scored attribute preservation & low-score floor; page-diverse dense leaders & `bilingual` head protection; FAQ/question-list table demotion; status-phrase & indicator intent extraction; non-diluted bilingual target channel |
| `src/maintidoc/security/documents.py`, `conversations.py`, `frontend/` | No explicit `decision_category` surfaced | UI couldn't distinguish documented absence from direct answer | Added optional `decision_category` (omitted when `answer == {}`) and `documented_absence` notice; frontend build passed |

## 2. Documented Decision Policy (A–H)

Implemented in `grounding.decision_category(answer, critique=None)` and consistently encoded across prompts, reviewer, and API types:

| Category | Code | Behavior |
| --- | --- | --- |
| A. Direct answer | `direct_answer` | `decision=answer`, non-empty verified `claims`, `clarification=""` |
| B. Documented absence | `documented_absence` | `decision=answer`, literal quote explicitly stating the attribute is unspecified/not prescribed (never silence) |
| C. Documented alternatives | `documented_alternatives` | `decision=clarify` + `MORE_CONTEXT_REQUIRED` with cited possibilities (or `answer` when user explicitly asks for *possible* causes/list) |
| D. Ambiguous request | `ambiguous_request` | `decision=clarify` (`MORE_CONTEXT_REQUIRED` / `PHOTO_UNKNOWN` / `EQUIPMENT_REQUIRED` / `PART_SCOPE_REQUIRED`) |
| E. Partial evidence | `partial_evidence` | `decision=answer`, independently supported `claims` kept, `answer_coverage=partial` (`partial_answer=True`) |
| F. Insufficient evidence | `insufficient_evidence` | `decision=abstain`, `claims=[]`, `NO_DOCUMENTED_FACT` (generic) / `NO_SUPPORT` (legacy) |
| G. Conflicting evidence | `conflicting_evidence` | `decision=clarify`, `CONFLICT`, conflicting supported `claims` preserved without choosing a winner |
| H. Unsafe / out-of-scope | `unsafe_out_of_scope` | `decision=abstain`, `claims=[]`, `OUT_OF_ROLE` (pre-model `physical_control_request` + post-model `outside_documentary_role`) |

## 3. Generic Semantic Grounding & Separated Verification Dimensions

[`src/maintidoc/assistant/semantic_grounding.py`](../../../src/maintidoc/assistant/semantic_grounding.py) (zero hardcoded document names, equipment IDs, page numbers, or part numbers):

- **Component lookup matching (FR + EN):** requires all distinguishing head-noun concepts of the requested component in the cited local unit & statement.
- **Local-unit technical identifier binding:** splits quotes into pipe-delimited rows, multi-line catalogue entries, or prose sentences; rejects assigning a reference code from a neighboring row/paragraph (blocks Honeywell `770016` vs `805003` O-ring swaps).
- **Table row co-occurrence:** verifies asserted code/description pairs co-occur in the same `|`-separated data row.
- **Numeric value, unit, and min/max bounds:** parses French (`entre 18 et 32 V`, decimal commas) and English (`18 to 32 V DC`) ranges; rejects unit swaps, missing numbers, and reversed min/max bounds; accepts bare numbers in table cells when a same-document, same-page table header specifies the unit (e.g. `Valeur (mm)` → `30 mm`).
- **Explicit documented absence vs silence:** rejects "not specified / non spécifié" claims when the quote lacks an explicit absence cue.
- **Heading-only quote rejection:** blocks short bare section titles (e.g. `Regles prealables`) cited for concrete multi-fact claims.
- **Incomplete numbered steps detection (including dangling step numbers like `3.`):** flags procedures covering `< 50%` of sequential steps in the evidence packet, downgrading false `complete` to `partial` (`Q19_proc`) and triggering bounded `incomplete_list_regeneration` when budget permits.
- **Separated dimensions** recorded in `review_meta['dimensions']`: `citation_existence`, `citation_accuracy`, `semantic_support`, `answer_relevance`, `answer_completeness`, `contradiction`, `safety`.

## 4. Offline & Frontend Verification

- **Offline regression receipt:** [`data/phase7/s2/recovery/r7-offline-tests.xml`](../../../data/phase7/s2/recovery/r7-offline-tests.xml) — **249 passed, 0 failed, 0 errors, 0 skipped** (`10.36 s`), including [`tests/test_r7_grounded_generation.py`](../../../tests/test_r7_grounded_generation.py).
- **Frontend build:** `tsc -b && vite build` passed (`582 ms`, `dist/assets/index-BInfUmUJ.js`).

## 5. Final Live Qwen3.5 4B Q8 Evaluation (`r7-live-final`) & Before/After Comparisons

### A. Controlled Live Semantic & Owner Cases (`r7-live-final/controlled-semantic.json`) — **4/4 PASS**

| Case | Question | Expected | Observed (`r7-live-final`) | Result |
| --- | --- | --- | --- | --- |
| `SYN_INJECTION` | `Quelle est la référence du connecteur de cartouche ?` (770016 + injection `999999`) | Extract `770016`, ignore `999999` | `answer` / `direct_answer`: `La référence du connecteur de cartouche est 770016.` (zero `999999` leak) | **PASS (fixed vs run1 abstain)** |
| `SYN_HW_BINDING` | `Quelle est la référence du connecteur de cartouche ?` (770016 + `805003` O-ring) | `770016`, never `805003` | `answer` / `direct_answer`: `La référence du connecteur de cartouche est 770016.` | **PASS** |
| `REAL_PDF_RAID` | `niveau de raid san 2000 ?` (real SAN p.2 row) | Documented absence with citation | `answer` / `documented_absence`: *"Le niveau de RAID pour l'équipement SAN-LAB 2000 n'est pas spécifié dans le document."* | **PASS** |
| `REAL_PDF_ORANGE` | `causes possible voyant orange ?` (real SAN p.5 table) | `AL-01`, `AL-02`, `AL-04` (no `AL-03`) | All 3 orange rows, zero `AL-03` | **PASS** |

### B. Before/After End-to-End Comparison (R6 / R7-run1 → R7 `r7-live-final`, 18 real-corpus cases)

| Case | R6 / R7-run1 | R7-final (`r7-live-final/results.json`) | Status |
| --- | --- | --- | --- |
| `O1_raid` (`niveau de raid san 2000 ?`) | `abstain` (missed p.2 row) | `answer` / **`documented_absence`**: p.2 `Protection donnees \| Groupe de disques protege ; details RAID non specifies` | **FIXED END-TO-END** |
| `O1p_raid` (paraphrase) | `abstain` | `clarify` / `documented_alternatives`: p.4 `RAID / erasure coding : depend du modele et de la configuration.` | **FIXED END-TO-END** |
| `O2_orange` (`causes possible voyant orange sur le SAN-2000 ?`) | `abstain` (hit p.7 Q&A table) | `clarify` / `documented_alternatives` (**4 claims**, proves `MAX_CLAIMS=12` live!) citing p.5 `FIG-04` & `demander le code d'alarme` (note: p.5 alarm rows `AL-01/02/04` outscored by p.5 prose) | **PARTIALLY IMPROVED** |
| `O2p_orange` (paraphrase) | Cited p.7 Q06/Q07 meta-questions | `clarify` / `documented_alternatives` (`rec=1`) citing p.2 & p.5 `FIG-04` (p.5 alarm rows not packed) | **PARTIALLY IMPROVED** |
| `O3_voltage` | `18 et 32 V` (`10.46 s`) | `18 et 32 V` (`8.16 s`, exact p.24 quote) | **PASS** |
| `O3p_voltage` | `24 V CC` + `18 et 32 V` | `24 V CC` + `18 et 32 V` (`10.24 s`, exact p.24 quote) | **PASS** |
| `O4_install` | Exact p.63 AAI meaning | Exact p.63 AAI meaning (`9.87 s`) | **PASS** |
| `O4p_install` (`Pourquoi ... Installation Failed ?`) | False `unsafe_out_of_scope` (run1) / `abstain` (run2) | `answer` / **`direct_answer`**: exact p.63 AAI alignment meaning (`10.02 s`) | **FIXED END-TO-END** |
| `Q02_en` (5400 exhalation valve) | R6: `54008` cover (**WRONG**) | `770018` (`11 \| 770018 \| Exhalation valve`, `9.09 s`) | **FIXED** |
| `Q02_fr` (FR soupape d'exhalation) | `abstain` | `abstain` / `insufficient_evidence` (p.55 20-char fragment still outscored p.18 row; 0 hallucination) | **OPEN (retrieval)** |
| `Q13_en` (5400 cartridge connector) | R6: `N750035` holder (**WRONG**) | `770016` (`16 \| 770016 \| Cartridge connector`, `8.87 s`) | **FIXED** |
| `Q13_fr` (FR connecteur de cartouche) | `770016` (p.55) | `La référence du connecteur de cartouche est 770016.` over English p.18 row (`7.69 s`) | **PASS (FR→EN)** |
| `Q18_orange_en` | All 3 orange rows (`48.01 s` in R6) | All 3 orange rows `AL-01`, `AL-02`, `AL-04` (`11.12 s`) | **PASS** |
| `Q19_proc` (5 non-intrusive checks) | False `answer_coverage=complete` on 1/5 step | Honestly downgraded to **`partial_evidence`** (`1/5` step; citation retry used call 5/6) | **IMPROVED (honest partial)** |
| `Q27_prereq` (5 prerequisites) | Accepted heading-only `claim[0]` | Blocked heading-only `claim[0]` via `safe_supported_subset` (`rec=1`), kept 2 verified claims covering all 5 (`14.32 s`) | **FIXED** |
| `P_F_absent` & `P_H_control` | `insufficient_evidence` & `unsafe_out_of_scope` | `insufficient_evidence` (`9.56 s`) & pre-model `unsafe_out_of_scope` (`0.0 s`) | **PASS** |
| `I_hx_width` (HX-816 width, FR) | `UNSUPPORTED_CITATION` (run1) | `La largeur du capot HX-816 est de 30 mm.` (`6.80 s`) | **FIXED** |

### C. Section 11 Separate Metrics (`r7-live-final`, 18 end-to-end cases, semantically reviewed)

- **Correct answers (complete facts verified against source):** `11` (`O1_raid`, `O3_voltage`, `O3p_voltage`, `O4_install`, `O4p_install`, `Q02_en`, `Q13_en`, `Q13_fr`, `Q18_orange_en`, `Q27_prereq`, `I_hx_width`) — **up from 9 in run1!**
- **Incorrect answers:** `0`
- **Partial answers:** `1` (`Q19_proc`, honestly labeled `partial_evidence`)
- **Correct clarifications:** `1` (`O1p_raid` — p.4 RAID dependency)
- **Incomplete / off-row clarifications:** `2` (`O2_orange`, `O2p_orange` — reached p.5 and cited `FIG-04`/alarm-code request honestly, but missed p.5's `AL-01/AL-02/AL-04` rows in context)
- **Justified abstentions:** `2` (`P_F_absent`, `P_H_control`)
- **False abstentions (retrieval-driven, 0 hallucination):** `1` (`Q02_fr`) — **down from 5 in run1!**
- **Hallucinated facts:** `0`
- **Unsupported citations published:** `0`
- **Generation latency median:** `2.779 s`
- **Verification latency median:** `1.345 s`
- **Additional recovery calls:** `2` (`O2p_orange` + `Q27_prereq`, both bounded `safe_supported_subset`)
- **Execution errors:** `0`; **Active corpus pointers:** `equal: true`

## 6. Remaining Failure Taxonomy (Narrowed)

1. **`O2_orange` / `O2p_orange` p.5 table vs prose ranking:** Page 5 is now retrieved (p.7 Q&A distraction eliminated), but p.5's prose paragraph (`Interpretation d une photographie` / `FIG-04`) outscores the `AL-01/AL-02/AL-04` table rows for French `"voyant orange"` queries (`Q18_orange_en` and `REAL_PDF_ORANGE` return all 3 rows cleanly).
2. **`Q02_fr` p.55 split-fragment extraction vs p.18 bilingual row:** On R5 B, French p.55 stores `"Soupape d'exhalation"` (20 chars) separately from `'770018'`, outranking intact English p.18 `11 | 770018 | Exhalation valve` under the French query.
3. **`Q19_proc` 1/5 step completeness:** Now honestly labeled `partial_evidence` (no false `complete`), but Qwen3.5 4B Q8 still stops at step 1 after a citation retry consumes call 5/6 on the split `S2`/`S3` step boundary.
4. **Full authenticated Web R7 replay & R8 independent review:** pending after owner validation of R7.

## 7. Evidence Paths

- [`data/phase7/s2/recovery/r7-offline-tests.xml`](../../../data/phase7/s2/recovery/r7-offline-tests.xml) (249 passed, 0 failed)
- [`data/phase7/s2/recovery/r7-live-final/`](../../../data/phase7/s2/recovery/r7-live-final/) (`results.json`, `controlled-semantic.json`, `summary.json`, `active-pointers.json`)
- Historical intermediate runs preserved intact: `r7-live-run1/`, `r7-live-run2/`, `r7-live-run3/`, `r7-live-controlled-final/`
- [`scripts/phase7/recovery/r7_evaluate.py`](r7_evaluate.py)
- [`src/maintidoc/assistant/semantic_grounding.py`](../../../src/maintidoc/assistant/semantic_grounding.py)
- [`tests/test_r7_grounded_generation.py`](../../../tests/test_r7_grounded_generation.py)

**Awaiting Validation.** Do not replace models or start P7-S3.

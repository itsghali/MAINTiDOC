# P6-S4 — Generic low-latency multimodal RAG recovery

## Scope and preserved checkpoints

Owner requirement 2026-12-14: low-latency RAG must work with newly imported documents (text, tables, images) and support the future Phase 7 live-video interaction EXT-INT-010. No document-specific answer or fixture-specific production routing. Phase 7 implementation still requires separate scope approval under AGENTS.md.

- Quality-screened checkpoint c24509584d56ada439a23863d1be0a837735db42: 87 focused tests and 6/6 warm answer checks; median 10.330 s, strict latency 2/6 PASS. Not a delivered baseline.
- Experimental checkpoint fad11ac6902d875b87740775b1a0698e0d980aa1: includes constrained quotes and unvalidated text-first preview work. Backed up as backup/p6-s4-reactive-20261214; quality-screened checkpoint backed up as backup/p6-s4-quality-screened-20261214.
- Continue on feat/p6-s4-generic-low-latency; keep the old branch and main intact. No merge or sprint closure before technical evidence and explicit owner acceptance.

## Observed interactive defects

1. Owner reports excessive latency for "Cause exacte de la panne quand voyant orange allumé ?" Legacy documentary_settings triggers visual placement on the noun voyant; corpus.prepare then hands off CUDA, unloading Qwen and disabling the CPU candidate retrieval route. This is a code-confirmed potential mechanism, not a measured trace of that particular request.
2. Owner reports ENCODING_FAILED at question encoding for "niveau RAID est utilisé par le SAN-LAB 2000". No exact worker diagnostic provided. The failing asset, process, operation and exception are unknown. Do not infer that the document, CUDA, RAM or embedding model is the cause.
3. Previous narrow benchmark bypassed documentary_settings and used only two named equipment questions in repeated warm screening. It did not establish generalization, app route parity or video readiness.

## Recovery sequence

| Gate | Work | Evidence required |
|---|---|---|
| G0 | Preserve checkpoints; inspect local changes and stash; no broad git add | Exact refs, tracked working tree, untracked data untouched |
| G1 | Resolve encoding failure using the sanitized worker operation, exception and placement | Same user query completes or correctly clarifies/abstains; no worker failure; repeated questions and text/photo alternation |
| G2 | Modality correctness | Text/table/OCR questions do not incur CUDA solely due to component names; explicit visual queries and actual camera input retain visual processing. Test text-first misses; evidence-driven visual escalation is pending |
| G3 | Generic retrieval and ranking | No dependency on a known product name, fixture identifier, page or expected answer; independent channel agreement and evidence coverage; preserve deep fallback when necessary; no arbitrary truncation |
| G4 | New documents | Import unseen native/scanned PDFs, table-rich and image-rich manuals, including at least two additional equipment families; verify extraction, table row/column relationships, provenance and citations |
| G5 | Resource scheduling | Evaluate actual CPU/GPU residency, separate text/visual paths, avoid unnecessary reloads; compare safe CPU visual or GPU coexistence only if supported by measured memory/quality |
| G6 | Representative holdout and security | Freeze 40 source-checked questions disjoint from tuning, covering factual, tables, diagnostics, visual-only, ambiguous and unsupported questions. Include unseen manuals, multiple documents, paraphrases, photos, conflicts and revoked/corrupted sources. Verify answer completeness and citations, no unsupported action; report failures without excluding them |
| G7 | Latency and UX | Measure warm p50/p95/max by modality, cold initialization separately, and actual submit-to-verified-render timing; retain existing strict <10 s warm objective, no silent relaxation. Report slow deep/visual cases. Immediate UI acknowledgement and safe verified streaming still need verification |
| G8 | Review and integration | Full regression, CI, reviewed diff and explicit human approval prior to merge and Phase 6 delivery |

## First candidate and diagnostics

The existing unvalidated text-first intent heuristic and experimental preview are inherited from the checkpoint. They are not a complete semantic router; explicit visual requests can still trigger expensive CUDA handoff, and title-based fast ranking is not a general solution. New preview failure diagnostics expose only the existing sanitized worker detail, requested modality, placement and elapsed time. No question content, raw exception text, paths or document bytes are included in this new diagnostic. No runtime fix is claimed for ENCODING_FAILED.

Start from the clean new branch using scripts/phase6/Start-P6S4Reactive.ps1 -GenericPreview. Run the focused suite before launch, then reproduce the two owner-reported interactive queries. Inspect the diagnostic expander on failure and the actual execution/route/timing on success. Do not upload or reindex documents unless the evidence shows they are missing or inconsistent. Do not publish raw execution artifacts or personal document contents to GitHub.

## Phase 7 preparation (proposal only)

Use one shared verified RAG service for chat, voice and camera turns. Separate media ingestion/ASR/TTS from document retrieval and model execution; associate selected camera frames with the current utterance; avoid running full RAG per video frame. Measure time from end of speech to first verified spoken content, full answer and interruption. Provisional design goals: acknowledgement < 0.5 s, first verified spoken content as quickly as quality permits, complete verified warm RAG < 10 s. Audio/video processing, model coexistence, speech latency, interruption and actual WebRTC delivery are not implemented or qualified here. No promise of a universal latency bound on current hardware.


## CHG-0297 — Actual four-document interactive evidence and adapter parity

Owner evidence at eef6009: 131 focused tests passed; interactive preview started after freeing port 8501. Initial readiness 231.3 s. Four complete UI responses (including safe clarifications): SAN-LAB RAID 40.287 s (backend 36.724, rerank 15.024), orange lamp 38.548 s (34.824, rerank 14.125), unnamed monitoring icon 50.66 s (46.92, rerank 16.045), AL-02 37.72 s (33.89, rerank 6.141). All four requests report CPU text placement and reused BGE/reranker, zero model loading for both worker calls, query 0.157–0.269 s, corpus retrieval 0.324–0.440 s. No ENCODING_FAILED reproduced; root cause not established. All four used deep ranking. Median UI 39.42 s. UI enqueue is not browser paint or voice latency.

Orange clarification is justified: the selected SAN alarm table identifies multiple orange states, and the selected source explicitly says a photo of the orange indicator does not establish the cause. The response could be more useful by conveying that ambiguity and asking for the alarm code, but must not invent a diagnosis. RAID selected chunks identify the equipment without any RAID level; source absence versus extraction/index/retrieval loss is unknown. AL-02 retrieves the procedure reference, not the actual steps; do not certify completeness. Icon answer retrieves correct passage without named title but still reranks. Do not add fixture-specific rules.

New candidate: explicitly bind the existing local-owner preview service factory to the same request-local adapter reuse mechanism as the scoped benchmark, independently for each question and each guarded display load. Check factory/config/document signature and fixed local principals. No cross-turn cache; never cache authority, PDFs, reports, verified answers or skip any existing checks. Capture sanitized exclusive timings separately for backend and verified session display; no all-candidate tracing or resource sampler in UI. Added mocked reuse/isolation/configuration/principal test and read-only Inspect-DocumentTerm.py operator diagnostic comparing literal native-PDF matches, extracted and indexed text, and existing retrieval/channel ranks. No model or ranking change in this increment. New tests/live performance not yet run. Code revision changes can invalidate old session runtime stamps; historical evidence remains untouched. No merge/closure or Phase 7 implementation.


## CHG-0298 — Document-independent ranking candidate and launch gate

Owner direction: Delivery First; do not use a particular manual or its question as the architecture's optimization target. The text candidate now uses verified dense cosine scores from the common embedding configuration and lexical coverage from the authorized candidate pool. It fuses ranks across documents, retains all candidates, uses a bounded neural prefix when independent signals are weak, competing or complex, and only skips the cross-encoder under conservative agreement. The generic path does not inspect document titles, hardcoded equipment names, catalogue codes, expected answers or the prior specialized query expansions. Neural ranking receives original passage text; source metadata and citation validation remain intact. This is a candidate policy, not a calibrated confidence score. French/English function-word rules, lexical coverage thresholds and depth limits are provisional. Cross-language performance, context coverage, generic tables/OCR and visual routes remain unqualified; legacy special handling outside this text ranking path is not removed. No retrieval authorization, citation, semantic review or action approval gate is bypassed.

Five synthetic ranking tests check filename invariance, competing evidence, procedures, cross-language fallback, invalid candidate identity and passage-only neural input. The launcher now provides `-TestOnly` (focused mocked regression including new ranking and service-binding tests), `-GenericPreview -Port 8502` (actual local UI), and `-Benchmark -Mode generic -ApplicationRouting -Qualification -Expanded` (existing frozen regression cases only, not independent holdout qualification). Missing timing is reported as null rather than zero. The independent holdout remains a separate requirement; do not tune on it. Run the local focused gate and then interactive preview on the same revision before selecting further optimizations. No reindex, dependency/model change, main merge or Phase 7 implementation. Target-machine tests and live quality/latency are pending.

## CHG-0299 — Bounded reranking and memory pressure recovery

The CHG-0298 screen reproduced `ENCODING_FAILED` on its cold prime after 270.584 s. Its sanitized diagnostic records Windows 1455 during reranker weight deserialization. Qwen preload consumed 69.941 s and the first encoder reply 186.105 s. This establishes the cause of that run's failure. The original RAID incident has no recorded worker diagnostic.

The generic preview prewarms the query encoder and answer model. The reranker loads when needed, with candidate prefixes of 3, 6 or 12. If its CPU weight loader reports memory exhaustion, the request continues with the fused, authorized ranking, records degraded ranking and keeps the query encoder resident. All other worker errors propagate. Answer generation, independent review, exact text citations and authorization still apply. The preview uses the same generic policy for visual retrieval and keeps verified images on their source pages. Contiguous excerpts prioritize matching text and preserve complete table rows that fit the evidence budget. Document profiles and names supply provenance only.

The 10 s objective applies to complete, verified responses. The bounded depths and degraded route require qualification across unseen documents. Image-only claims still require textual support in the existing answer contract.

Local reproduction through the real governed application service, with browser rendering outside the measurement. The first recovery run returned both safe non-answers but replaced the CPU helper after the memory failure. The corrected CPU protocol now keeps serving after that specific failure. The final run completed the initial RAID request in 163.834 s, the warm orange-indicator request in 6.712 s (clarification) and the warm RAID request in 9.376 s (abstention). Both warm requests reused the encoder with zero weight-loading time. All three completed through degraded ranking without a worker error escaping or an MCP call. The native corpus text explicitly leaves the RAID details unspecified. Evidence is local under `scratch/p6-s4-recovery/chg0299-worker-retention-20261215T010214Z`. Reference and selected regressions passed 749 tests before the last protocol change. Its targeted regression passed 62 tests. These runs cover two reported cases. Generalized latency, answer-bearing cases and all modalities remain open.
